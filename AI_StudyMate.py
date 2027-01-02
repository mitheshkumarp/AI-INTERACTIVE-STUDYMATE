import time

import streamlit as st

import progress
from ingest import extract_pages, chunk_pages, store_chunks, get_collection
from learning import generate_summary, generate_quiz
import lava
from llm import answer_question, NOT_AVAILABLE
from puzzles import pick_puzzles
from retrieval import search, relevant_hits

st.set_page_config(page_title="AI StudyMate", page_icon="📚", layout="wide")

TIGHT_TOP = True  # True removes the empty gap at the top of the page. Set False for pure Streamlit.

BREAK_OPTIONS = {"Off": 0, "Every 25 minutes": 25 * 60, "Every 45 minutes": 45 * 60}

progress.init_db()  # creates the SQLite tables the first time

# ---------- Session state ----------
defaults = {
    "messages": [],
    "doc": None,
    "summary": None,
    "quiz": None,
    "quiz_version": 0,
    "quiz_result": None,
}
for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


@st.cache_resource(show_spinner="Loading the search model (first start only)...")
def warm_up():
    # Load the embedding model and open ChromaDB once per server session
    return get_collection()


# ---------- Backend helpers ----------
def process_document(uploaded):
    # Extract, chunk and index the PDF. Returns info about it.
    warm_up()
    pages = extract_pages(uploaded.getvalue(), uploaded.name)
    chunks = chunk_pages(pages)
    store_chunks(chunks)
    return {"name": uploaded.name, "pages": pages, "chunks": len(chunks)}


def get_answer(question):
    # Search the PDF, ask Gemini, and return one assistant message with its sources
    file_name = st.session_state.doc["name"]
    hits = search(question, file_name=file_name)
    good = relevant_hits(hits)
    if not good:
        return {"role": "assistant", "kind": "notice", "content": NOT_AVAILABLE, "sources": []}

    answer, used_pages = answer_question(question, good)
    if answer == NOT_AVAILABLE:
        return {"role": "assistant", "kind": "notice", "content": NOT_AVAILABLE, "sources": []}

    shown = [h for h in good if h["page"] in used_pages] or good
    sources, seen = [], set()
    for h in shown:
        if (h["file"], h["page"]) not in seen:
            seen.add((h["file"], h["page"]))
            sources.append({"file": h["file"], "page": h["page"], "excerpt": h["text"][:160]})
    return {"role": "assistant", "kind": "answer", "content": answer, "sources": sources}


def start_break_reminder(seconds):
    # Shows a gentle pop-up every few minutes. The timer starts when you pick it or open the page.
    if not seconds:
        return
    key = f"last_break_{seconds}"

    def tick():
        now = time.time()
        last = st.session_state.get(key)
        if last is None:
            st.session_state[key] = now
        elif now - last >= seconds - 5:
            st.session_state[key] = now
            st.toast(
                "Time for a short break. Stand up, drink some water and rest your eyes.",
                icon=":material/self_improvement:",
            )

    st.fragment(run_every=seconds)(tick)()


# ---------- Sidebar: upload and process ----------
with st.sidebar:
    st.header(":material/folder_open: Your notes")
    uploaded_file = st.file_uploader("Upload a PDF", type="pdf")

    process_clicked = st.button(
        "Process document",
        type="primary",
        icon=":material/play_arrow:",
        disabled=uploaded_file is None,
        width="stretch",
    )
    if process_clicked and uploaded_file is not None:
        try:
            with st.spinner("Processing the PDF..."):
                st.session_state.doc = process_document(uploaded_file)
            st.session_state.messages = []
            st.session_state.summary = None
            st.session_state.quiz = None
            st.session_state.quiz_result = None
        except Exception as e:
            st.error(f"Could not process the PDF: {e}")

    # Status indicator
    doc = st.session_state.doc
    st.markdown("**Status**")
    if uploaded_file is None:
        st.badge("No PDF uploaded", icon=":material/upload_file:", color="gray")
    elif doc and doc["name"] == uploaded_file.name:
        st.badge("Ready", icon=":material/check_circle:", color="green")
        st.caption(doc["name"])
        c1, c2 = st.columns(2)
        c1.metric("Pages", len(doc["pages"]), border=True)
        c2.metric("Chunks", doc["chunks"], border=True)
        if doc["chunks"] == 0:
            st.warning("No readable text found. Scanned PDFs are not supported yet.")
    else:
        st.badge("Not processed yet", icon=":material/hourglass_top:", color="orange")
        st.caption(uploaded_file.name)

    if TIGHT_TOP:
        st.markdown(
            "<style>.block-container, div[data-testid='stMainBlockContainer']"
            " { padding-top: 3rem; }</style>",
            unsafe_allow_html=True,
        )

    st.divider()
    st.markdown("**Study settings**")
    focus_mode = st.toggle(
        "Focus mode",
        value=False,
        help="Hides the puzzle box so nothing distracts you while you read.",
    )
    reminder = st.selectbox(
        "Break reminder",
        list(BREAK_OPTIONS),
        index=1,
        help="A gentle pop-up to rest your eyes.",
    )
    lava_on = st.toggle(
        "Lava background",
        value=False,
        help="Decorative. It looks best with the dark theme. Keep it off for long study sessions.",
    )
    st.caption("Light or dark: top right menu, then Settings.")

    if st.button("Clear chat", icon=":material/delete:", width="stretch"):
        st.session_state.messages = []
        st.rerun()

    start_break_reminder(BREAK_OPTIONS[reminder])
    if lava_on:
        lava.apply()

ready = st.session_state.doc is not None

# ---------- Main page ----------
st.subheader(":material/menu_book: :primary[AI StudyMate]")
st.caption("Answers come only from your PDF, with the page number shown.")

tab_chat, tab_summary, tab_quiz, tab_progress = st.tabs(
    [
        ":material/chat: Chat",
        ":material/summarize: Summary",
        ":material/quiz: Quiz",
        ":material/monitoring: Progress",
    ]
)


def show_message(m):
    # Writes one message into the current chat bubble
    if m.get("kind") == "notice":
        st.warning(m["content"], icon=":material/block:")
    else:
        st.write(m["content"])
        for s in m.get("sources", []):
            st.caption(f":material/menu_book: {s['file']}, page {s['page']}")


USER_AVATAR = ":material/school:"
BOT_AVATAR = ":material/auto_stories:"

CHAT_HEIGHT = 300  # height of the scrolling chat window in pixels (raise it on a big screen)
RIGHT_HEIGHT = CHAT_HEIGHT + 80  # the right panel is as tall as the chat window plus the input bar

# ----- Tab 1: Chat -----
with tab_chat:
    left, right = st.columns([2, 1], gap="large")

    with left:
        # Messages scroll inside this window, and the input bar sits right under it
        try:
            history = st.container(height=CHAT_HEIGHT, border=False, autoscroll=True)
        except TypeError:  # older Streamlit without the autoscroll option
            history = st.container(height=CHAT_HEIGHT, border=False)
        prompt = st.chat_input(
            "Ask a question about your notes" if ready else "Process a PDF first",
            disabled=not ready,
        )

    with right:
        side = st.container(height=RIGHT_HEIGHT, border=False)
    with side:
        source_box = st.container(border=True)
        break_box = None if focus_mode else st.container(border=True)

    asked = sum(1 for m in st.session_state.messages if m["role"] == "user")
    seed = asked + (1 if prompt else 0)

    if break_box is not None:
        with break_box:
            st.markdown(":material/extension: **Brain break**")
            st.caption("Something to chew on while you wait.")
            for p in pick_puzzles(seed, 2):
                st.write(p["q"])
                with st.expander("Show answer"):
                    st.write(p["a"])

    with history:
        if not ready:
            st.info("Upload a PDF in the sidebar and click Process document to start.", icon=":material/info:")
        elif not st.session_state.messages and not prompt:
            st.info(
                "Ask anything about your notes. Questions the PDF cannot answer get a not-available message.",
                icon=":material/chat_bubble:",
            )

        for m in st.session_state.messages:
            with st.chat_message(m["role"], avatar=USER_AVATAR if m["role"] == "user" else BOT_AVATAR):
                show_message(m)

        if prompt:
            with st.chat_message("user", avatar=USER_AVATAR):
                st.write(prompt)
            st.session_state.messages.append({"role": "user", "content": prompt})

            with st.chat_message("assistant", avatar=BOT_AVATAR):
                try:
                    with st.spinner("Searching your notes..."):
                        reply = get_answer(prompt)
                    show_message(reply)
                    st.session_state.messages.append(reply)
                except Exception as e:
                    st.error(f"Something went wrong: {e}")

    with source_box:
        st.markdown(":material/menu_book: **Source**")
        last = next(
            (m for m in reversed(st.session_state.messages) if m["role"] == "assistant"),
            None,
        )
        if last and last.get("sources"):
            s = last["sources"][0]
            st.metric("Page number", s["page"])
            st.caption(f"File: {s['file']}")
            st.markdown(f"> {s['excerpt']}")
            if len(last["sources"]) > 1:
                others = ", ".join(str(x["page"]) for x in last["sources"][1:])
                st.caption(f"Also used: page {others}")
        elif last:
            st.write("No supporting page. The PDF does not contain this answer.")
        else:
            st.caption("The page that supports each answer will appear here.")

# ----- Tab 2: Summary -----
with tab_summary:
    st.subheader("Summary of your notes")
    if not ready:
        st.info("Process a PDF first.", icon=":material/info:")
    else:
        st.caption(f"Document: {st.session_state.doc['name']}")
        if st.button("Generate summary", type="primary", icon=":material/auto_awesome:"):
            try:
                with st.spinner("Writing the summary..."):
                    st.session_state.summary = generate_summary(st.session_state.doc["pages"])
            except Exception as e:
                st.error(f"Could not create the summary: {e}")

        if st.session_state.summary:
            with st.container(border=True):
                st.markdown(st.session_state.summary)
            st.download_button(
                "Download summary",
                data=st.session_state.summary,
                file_name="summary.md",
                icon=":material/download:",
            )
        else:
            st.caption("Click the button to create a summary and revision points.")

# ----- Tab 3: Quiz -----
with tab_quiz:
    st.subheader("Practice quiz")
    if not ready:
        st.info("Process a PDF first.", icon=":material/info:")
    else:
        if st.button("Generate quiz", type="primary", icon=":material/auto_awesome:"):
            try:
                with st.spinner("Writing the questions..."):
                    st.session_state.quiz = generate_quiz(st.session_state.doc["pages"])
                st.session_state.quiz_version += 1
                st.session_state.quiz_result = None
            except Exception as e:
                st.error(f"Could not create the quiz: {e}")

        if st.session_state.quiz is None:
            st.caption("Click the button to create questions from your PDF.")
        else:
            mcqs = st.session_state.quiz
            version = st.session_state.quiz_version

            with st.form("quiz_form"):
                for i, q in enumerate(mcqs):
                    with st.container(border=True):
                        st.markdown(f":blue-badge[{q['topic']}]")
                        st.radio(
                            f"Q{i + 1}. {q['question']}",
                            q["options"],
                            index=None,
                            key=f"quiz_{version}_{i}",
                        )
                submitted = st.form_submit_button(
                    "Submit answers", type="primary", icon=":material/send:"
                )

            if submitted:
                results = []
                for i, q in enumerate(mcqs):
                    chosen = st.session_state.get(f"quiz_{version}_{i}")
                    results.append({
                        "q": q,
                        "chosen": chosen,
                        "correct": chosen == q["answer"],
                    })
                st.session_state.quiz_result = results

                # Save the result in SQLite for the Progress tab
                progress.save_attempt(
                    st.session_state.doc["name"],
                    [{"topic": r["q"]["topic"], "question": r["q"]["question"], "correct": r["correct"]}
                     for r in results],
                )
                if all(r["correct"] for r in results):
                    st.balloons()
                st.toast("Score saved to your progress", icon=":material/task_alt:")

            results = st.session_state.quiz_result
            if results:
                score = sum(r["correct"] for r in results)
                total = len(results)
                percent = round(100 * score / total)

                st.subheader("Your score")
                with st.container(border=True):
                    m1, m2 = st.columns([1, 3], vertical_alignment="center")
                    m1.metric("Score", f"{score}/{total}")
                    m2.progress(score / total, text=f"{percent}% correct")

                for i, r in enumerate(results):
                    q = r["q"]
                    label = f"Q{i + 1} ({q['topic']})"
                    if r["chosen"] is None:
                        st.warning(f"{label}: not answered. Correct answer: {q['answer']}", icon=":material/help:")
                    elif r["correct"]:
                        st.success(f"{label}: correct, {q['answer']}", icon=":material/check_circle:")
                    else:
                        st.error(
                            f"{label}: you chose {r['chosen']}. Correct answer: {q['answer']}",
                            icon=":material/cancel:",
                        )
                    if q["explanation"]:
                        st.caption(q["explanation"])

# ----- Tab 4: Progress -----
with tab_progress:
    st.subheader("Progress dashboard")

    scores = progress.get_scores()
    topics = progress.get_topics()

    if scores.empty:
        st.info("No quizzes taken yet. Take a quiz and your scores and weak topics will appear here.", icon=":material/info:")
    else:
        weak = topics[topics["Accuracy"] < progress.WEAK_LIMIT]
        avg = round(scores["Score (%)"].mean())
        latest = int(scores["Score (%)"].iloc[-1])

        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Topics covered", len(topics), border=True)
        k2.metric("Quizzes taken", len(scores), border=True)
        k3.metric("Average score", f"{avg}%", delta=f"{latest - avg:+d}% latest vs average", border=True)
        k4.metric("Weak topics", len(weak), border=True)

        col_a, col_b = st.columns(2, gap="large")
        with col_a.container(border=True):
            st.markdown(":material/bar_chart: **Accuracy by topic**")
            st.bar_chart(topics.set_index("Topic")["Accuracy"], horizontal=True)
        with col_b.container(border=True):
            st.markdown(":material/show_chart: **Quiz scores over time**")
            st.line_chart(scores.set_index("Quiz"))

        st.markdown(":material/warning: **Weak areas to practise**")
        if weak.empty:
            st.success("No weak topics. Keep it up!")
        else:
            cols = st.columns(min(len(weak), 4))
            for col, (_, row) in zip(cols, weak.head(4).iterrows()):
                with col.container(border=True):
                    st.markdown(f"**{row['Topic']}**")
                    st.progress(int(row["Accuracy"]) / 100, text=f"{row['Accuracy']}% accuracy")
                    st.caption(f"{row['Correct']} of {row['Questions']} questions correct.")

        with st.expander("All topics"):
            st.dataframe(
                topics,
                hide_index=True,
                width="stretch",
                column_config={
                    "Accuracy": st.column_config.ProgressColumn(
                        "Accuracy", min_value=0, max_value=100, format="%d%%"
                    )
                },
            )

        if st.button("Reset progress", icon=":material/restart_alt:"):
            progress.reset_progress()
            st.rerun()