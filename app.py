import time

import pandas as pd
import pymupdf
import streamlit as st

from puzzles import pick_puzzles

# Set to True later to connect the real backend (ingest, retrieval, llm).
# While it is False, every tab uses placeholder data.
USE_REAL_BACKEND = False

NOT_AVAILABLE = "This information is not available in the uploaded material."

st.set_page_config(page_title="AI StudyMate", page_icon="📚", layout="wide")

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


# ---------- Placeholder data ----------
DUMMY_QUIZ = [
    {
        "question": "Which FSMO role gives each domain controller a block of Relative IDs?",
        "options": ["Schema Master", "RID Master", "PDC Emulator", "Infrastructure Master"],
        "answer": "RID Master",
        "topic": "FSMO roles",
        "explanation": "The RID Master hands out blocks of Relative IDs, so every object gets a unique SID.",
    },
    {
        "question": "In Group Policy processing (LSDOU), which level is applied last?",
        "options": ["Local", "Site", "Domain", "OU"],
        "answer": "OU",
        "topic": "Group Policy",
        "explanation": "Later levels override earlier ones, so the OU level is applied last.",
    },
    {
        "question": "Which email protocol keeps messages on the server and syncs read status across devices?",
        "options": ["POP3", "IMAP", "SMTP", "RADIUS"],
        "answer": "IMAP",
        "topic": "Email protocols",
        "explanation": "IMAP leaves emails on the server, so the read status syncs between devices.",
    },
    {
        "question": "Which DNS record maps a name to an IP address?",
        "options": ["A record", "MX record", "CNAME record", "Alias"],
        "answer": "A record",
        "topic": "DNS",
        "explanation": "An A record maps a name to an IP address. MX points to mail servers.",
    },
]
DUMMY_SHORT_QUESTION = "In one line: what does NPS do when it acts as a RADIUS server?"
DUMMY_SHORT_ANSWER = "It authenticates and authorizes users who connect through WiFi, VPN or 802.1X devices."

DUMMY_PROGRESS = pd.DataFrame(
    {
        "Topic": ["Group Policy", "FSMO roles", "DNS", "Email protocols", "DevOps and CI/CD"],
        "Pages": ["2-4", "8", "8", "4, 9", "5, 7"],
        "Questions asked": [6, 4, 3, 5, 2],
        "Quiz accuracy": [85, 40, 55, 90, 70],
    }
)
DUMMY_SCORES = pd.DataFrame(
    {"Score (%)": [50, 60, 55, 70, 75]},
    index=["Quiz 1", "Quiz 2", "Quiz 3", "Quiz 4", "Quiz 5"],
)
WEAK_LIMIT = 60


# ---------- Backend functions (placeholders now, real calls later) ----------
def process_document(uploaded):
    # Reads the PDF and returns basic info about it
    data = uploaded.getvalue()
    if USE_REAL_BACKEND:
        from ingest import extract_pages, chunk_pages, store_chunks

        pages = extract_pages(data, uploaded.name)
        chunks = chunk_pages(pages)
        store_chunks(chunks)
        return {"name": uploaded.name, "pages": len(pages), "chunks": len(chunks)}

    time.sleep(1)  # pretend to work
    pdf = pymupdf.open(stream=data, filetype="pdf")
    page_count = pdf.page_count
    pdf.close()
    return {"name": uploaded.name, "pages": page_count, "chunks": None}


def get_answer(question):
    # Returns one assistant message with its sources
    file_name = st.session_state.doc["name"]

    if USE_REAL_BACKEND:
        from retrieval import search, relevant_hits
        from llm import answer_question

        hits = search(question)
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
                sources.append({"file": h["file"], "page": h["page"], "excerpt": h["text"][:220]})
        return {"role": "assistant", "kind": "answer", "content": answer, "sources": sources}

    time.sleep(0.8)  # pretend to think
    off_topic = ("weather", "cricket", "movie", "football", "capital of")
    if any(word in question.lower() for word in off_topic):
        return {"role": "assistant", "kind": "notice", "content": NOT_AVAILABLE, "sources": []}
    return {
        "role": "assistant",
        "kind": "answer",
        "content": (
            f"This is a placeholder answer to: {question}\n\n"
            "When the backend is connected, the answer will be written only from your uploaded PDF."
        ),
        "sources": [{
            "file": file_name,
            "page": 3,
            "excerpt": "Placeholder excerpt: the sentence from the PDF that supports the answer will appear here.",
        }],
    }


def get_summary():
    time.sleep(1)
    return {
        "topics": ["Active Directory", "Group Policy", "FSMO roles", "CI/CD", "FSRM"],
        "key_points": [
            "Active Directory stores users, groups and computers as objects in a hierarchy.",
            "Group Policy applies settings in the order Local, Site, Domain, OU.",
            "Five FSMO roles are spread across domain controllers.",
            "CI/CD checks every pipeline step before the next one runs.",
        ],
        "revision": [
            "Hard quota blocks users, soft quota only warns.",
            "IMAP keeps mail on the server, POP3 downloads it.",
            "An A record maps a name to an IP address.",
        ],
    }


def get_quiz():
    return DUMMY_QUIZ, DUMMY_SHORT_QUESTION, DUMMY_SHORT_ANSWER


# ---------- Sidebar: upload and process ----------
STARTERS = [
    "What is FSMO?",
    "Explain the LSDOU order",
    "POP3 versus IMAP",
    "What is the weather today?",
]


def pick_starter(text):
    st.session_state.pending = text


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
        with st.spinner("Processing the PDF..."):
            st.session_state.doc = process_document(uploaded_file)
        st.session_state.messages = []

    # Status indicator
    doc = st.session_state.doc
    st.markdown("**Status**")
    if uploaded_file is None:
        st.badge("No PDF uploaded", icon=":material/upload_file:", color="gray")
    elif doc and doc["name"] == uploaded_file.name:
        st.badge("Ready", icon=":material/check_circle:", color="green")
        st.caption(doc["name"])
        c1, c2 = st.columns(2)
        c1.metric("Pages", doc["pages"], border=True)
        c2.metric("Chunks", doc["chunks"] if doc["chunks"] is not None else "-", border=True)
    else:
        st.badge("Not processed yet", icon=":material/hourglass_top:", color="orange")
        st.caption(uploaded_file.name)

    st.divider()
    if st.button("Clear chat", icon=":material/delete:", width="stretch"):
        st.session_state.messages = []
        st.rerun()

    if not USE_REAL_BACKEND:
        st.caption("Placeholder mode: answers and scores are sample data.")

ready = st.session_state.doc is not None

# ---------- Main page ----------
st.title(":material/menu_book: AI StudyMate")
st.markdown(
    "Ask questions, get summaries and practise quizzes, all from your own PDF.  \n"
    ":green-badge[:material/verified: Answers only from your PDF] "
    ":blue-badge[:material/format_list_numbered: Page citations] "
    ":orange-badge[:material/quiz: Quizzes] "
    ":violet-badge[:material/monitoring: Progress tracking]"
)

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

# ----- Tab 1: Chat -----
with tab_chat:
    left, right = st.columns([2, 1], gap="large")

    with left:
        history = st.container()
        typed = st.chat_input(
            "Ask a question about your notes" if ready else "Process a PDF first",
            disabled=not ready,
        )

    prompt = typed or st.session_state.pop("pending", None)

    with right:
        source_box = st.container(border=True)
        break_box = st.container(border=True)

    asked = sum(1 for m in st.session_state.messages if m["role"] == "user")
    seed = asked + (1 if prompt else 0)

    with break_box:
        st.markdown(":material/extension: **Brain break**")
        st.caption("Something to chew on while you wait.")
        for p in pick_puzzles(seed):
            st.write(p["q"])
            with st.expander("Show answer"):
                st.write(p["a"])

    with history:
        if not ready:
            st.info("Upload a PDF in the sidebar and click Process document to start.", icon=":material/info:")
        elif not st.session_state.messages and not prompt:
            st.markdown("**Try asking**")
            cols = st.columns(2)
            for i, text in enumerate(STARTERS):
                cols[i % 2].button(
                    text,
                    key=f"starter_{i}",
                    on_click=pick_starter,
                    args=(text,),
                    width="stretch",
                )
            st.caption("The last one is off-topic, to show the not-available message.")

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
            with st.spinner("Writing the summary..."):
                st.session_state.summary = get_summary()

        summary = st.session_state.summary
        if summary:
            k1, k2, k3 = st.columns(3)
            k1.metric("Topics", len(summary["topics"]), border=True)
            k2.metric("Key points", len(summary["key_points"]), border=True)
            k3.metric("Revision points", len(summary["revision"]), border=True)

            st.markdown(" ".join(f":blue-badge[{t}]" for t in summary["topics"]))

            col_a, col_b = st.columns(2, gap="large")
            with col_a.container(border=True):
                st.markdown(":material/lightbulb: **Key points**")
                for point in summary["key_points"]:
                    st.markdown(f"- {point}")
            with col_b.container(border=True):
                st.markdown(":material/bolt: **Quick revision**")
                for point in summary["revision"]:
                    st.markdown(f"- {point}")
        else:
            st.caption("Click the button to create a summary and revision points.")

# ----- Tab 3: Quiz -----
with tab_quiz:
    st.subheader("Practice quiz")
    if not ready:
        st.info("Process a PDF first.", icon=":material/info:")
    else:
        if st.button("Generate quiz", type="primary", icon=":material/auto_awesome:"):
            st.session_state.quiz = get_quiz()
            st.session_state.quiz_version += 1
            st.session_state.quiz_result = None

        if st.session_state.quiz is None:
            st.caption("Click the button to create sample questions.")
        else:
            mcqs, short_q, short_a = st.session_state.quiz
            version = st.session_state.quiz_version

            with st.form("quiz_form"):
                for i, q in enumerate(mcqs):
                    with st.container(border=True):
                        st.markdown(f":blue-badge[{q['topic']}]")
                        st.radio(
                            f"Q{i + 1}. {q['question']}",
                            q["options"],
                            index=None,
                            horizontal=True,
                            key=f"quiz_{version}_{i}",
                        )
                with st.container(border=True):
                    st.markdown(":gray-badge[Short answer]")
                    st.text_area(
                        f"Q{len(mcqs) + 1}. {short_q}",
                        key=f"quiz_{version}_short",
                        height=80,
                    )
                submitted = st.form_submit_button(
                    "Submit answers", type="primary", icon=":material/send:"
                )

            if submitted:
                results = []
                for i, q in enumerate(mcqs):
                    chosen = st.session_state.get(f"quiz_{version}_{i}")
                    results.append({"q": q, "chosen": chosen, "correct": chosen == q["answer"]})
                st.session_state.quiz_result = results
                if all(r["correct"] for r in results):
                    st.balloons()
                st.toast("Answers submitted", icon=":material/task_alt:")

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
                    st.caption(q["explanation"])

                with st.expander("Model answer for the short question"):
                    st.write(short_a)

# ----- Tab 4: Progress -----
with tab_progress:
    st.subheader("Progress dashboard")
    st.caption("Sample data for now. Real scores will be saved in SQLite later.")

    avg = round(DUMMY_SCORES["Score (%)"].mean())
    weak = DUMMY_PROGRESS[DUMMY_PROGRESS["Quiz accuracy"] < WEAK_LIMIT]

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Topics covered", len(DUMMY_PROGRESS), border=True)
    k2.metric("Quizzes taken", len(DUMMY_SCORES), border=True)
    k3.metric("Average score", f"{avg}%", delta="+5% since Quiz 4", border=True)
    k4.metric("Weak topics", len(weak), border=True)

    col_a, col_b = st.columns(2, gap="large")
    with col_a.container(border=True):
        st.markdown(":material/bar_chart: **Accuracy by topic**")
        st.bar_chart(DUMMY_PROGRESS.set_index("Topic")["Quiz accuracy"], horizontal=True)
    with col_b.container(border=True):
        st.markdown(":material/show_chart: **Quiz scores over time**")
        st.line_chart(DUMMY_SCORES)

    st.markdown(":material/warning: **Weak areas to practise**")
    if weak.empty:
        st.success("No weak topics. Keep it up!")
    else:
        cols = st.columns(len(weak))
        for col, (_, row) in zip(cols, weak.iterrows()):
            with col.container(border=True):
                st.markdown(f"**{row['Topic']}**")
                st.progress(int(row["Quiz accuracy"]) / 100, text=f"{row['Quiz accuracy']}% accuracy")
                st.caption(f"Pages {row['Pages']}. Take another quiz on this topic.")

    with st.expander("All topics covered", expanded=False):
        st.dataframe(
            DUMMY_PROGRESS,
            hide_index=True,
            width="stretch",
            column_config={
                "Quiz accuracy": st.column_config.ProgressColumn(
                    "Quiz accuracy", min_value=0, max_value=100, format="%d%%"
                )
            },
        )