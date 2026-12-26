import html

import streamlit as st

from ingest import extract_pages, chunk_pages, store_chunks, get_collection
from retrieval import search, relevant_hits
from llm import answer_question, NOT_AVAILABLE
from puzzles import pick_puzzles

st.set_page_config(page_title="AI StudyMate", page_icon="📚", layout="wide")

STYLE = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:wght@600;800&display=swap');

.block-container { max-width: 1240px; padding-top: 2.2rem; }

.hero-title {
    font-family: 'Bricolage Grotesque', sans-serif;
    font-weight: 800;
    font-size: 2.6rem;
    line-height: 1.1;
    color: #1D2B4A;
    margin: 0 0 0.35rem 0;
}
.hero-sub {
    color: #4A5B7C;
    font-size: 1.05rem;
    max-width: 34rem;
    margin: 0 0 1.4rem 0;
}

.src {
    display: inline-block;
    background: #FFE066;
    color: #1D2B4A;
    padding: 0.12rem 0.55rem;
    border-radius: 4px;
    font-size: 0.82rem;
    margin: 0.2rem 0.4rem 0.2rem 0;
}
.src b { margin-right: 0.35rem; }

.card {
    background-color: #FFF9D6;
    background-image: repeating-linear-gradient(
        to bottom, transparent 0, transparent 27px, #D6E1F5 27px, #D6E1F5 28px);
    border: 1px solid #E6D78A;
    border-radius: 6px;
    padding: 1rem 1.15rem 1.1rem 1.15rem;
}
.card-title {
    font-family: 'Bricolage Grotesque', sans-serif;
    font-weight: 600;
    font-size: 1.3rem;
    color: #1D2B4A;
    margin: 0;
}
.card-sub { color: #4A5B7C; font-size: 0.92rem; margin: 0.15rem 0 0.9rem 0; }
.pz { color: #1D2B4A; line-height: 1.55; margin: 0 0 1rem 0; }
.pz details { margin-top: 0.3rem; }
.pz summary { color: #2F5BEA; cursor: pointer; font-size: 0.9rem; }
.pz .ans { margin-top: 0.3rem; font-weight: 600; }
</style>
"""

st.markdown(STYLE, unsafe_allow_html=True)

if "messages" not in st.session_state:
    st.session_state.messages = []


def sources_html(sources):
    chips = "".join(
        f'<span class="src"><b>p. {page}</b>{html.escape(file)}</span>'
        for file, page in sources
    )
    return chips


def puzzle_card_html(puzzles):
    items = ""
    for p in puzzles:
        items += (
            '<div class="pz">'
            f"{html.escape(p['q'])}"
            "<details><summary>Show answer</summary>"
            f'<div class="ans">{html.escape(p["a"])}</div>'
            "</details></div>"
        )
    return (
        '<div class="card">'
        '<p class="card-title">Brain break</p>'
        '<p class="card-sub">Something to chew on while your answer loads.</p>'
        f"{items}</div>"
    )


def render_message(m, show_debug):
    avatar = "🧑‍🎓" if m["role"] == "user" else "📚"
    with st.chat_message(m["role"], avatar=avatar):
        if m.get("kind") == "notice":
            st.warning(m["content"])
        else:
            st.markdown(m["content"])
        if m.get("sources"):
            st.markdown(sources_html(m["sources"]), unsafe_allow_html=True)
        if show_debug and m.get("debug"):
            st.caption("Match distances (smaller is closer): " + " | ".join(m["debug"]))


def run_query(question):
    hits = search(question)
    good = relevant_hits(hits)
    debug = [f"{h['file']} p.{h['page']} = {h['distance']:.2f}" for h in hits]

    if not good:
        return {"role": "assistant", "kind": "notice", "content": NOT_AVAILABLE,
                "sources": [], "debug": debug}

    answer, used_pages = answer_question(question, good)
    if answer == NOT_AVAILABLE:
        return {"role": "assistant", "kind": "notice", "content": NOT_AVAILABLE,
                "sources": [], "debug": debug}

    shown = [h for h in good if h["page"] in used_pages] or good
    sources = []
    for h in shown:
        pair = (h["file"], h["page"])
        if pair not in sources:
            sources.append(pair)
    return {"role": "assistant", "kind": "answer", "content": answer,
            "sources": sources, "debug": debug}


# ---------- Sidebar: PDF upload and indexing ----------
with st.sidebar:
    st.markdown("### Your notes")
    uploaded_file = st.file_uploader("Add a PDF", type="pdf")
    show_debug = st.toggle("Show match distances", value=False)

    if uploaded_file is not None:
        pages = extract_pages(uploaded_file.getvalue(), uploaded_file.name)
        chunks = chunk_pages(pages)

        c1, c2 = st.columns(2)
        c1.metric("Pages", len(pages))
        c2.metric("Chunks", len(chunks))

        if st.button("Index this PDF", type="primary", use_container_width=True):
            with st.spinner("Creating embeddings and saving..."):
                saved = store_chunks(chunks)
            st.success(f"Saved {saved} chunks.")

    try:
        indexed = get_collection().count()
    except Exception:
        indexed = 0
    st.caption(f"{indexed} chunks in the search index")

    if st.button("Clear chat", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

# ---------- Main area ----------
left, right = st.columns([2.3, 1], gap="large")

with left:
    st.markdown(
        '<p class="hero-title">AI StudyMate</p>'
        '<p class="hero-sub">Ask questions about your own notes. '
        "Every answer points to the page it came from.</p>",
        unsafe_allow_html=True,
    )
    history = st.container()
    prompt = st.chat_input("Ask a question about your notes")

# A new puzzle set for every question asked
questions_asked = sum(1 for m in st.session_state.messages if m["role"] == "user")
seed = questions_asked + (1 if prompt else 0)

with right:
    st.markdown(puzzle_card_html(pick_puzzles(seed)), unsafe_allow_html=True)

with history:
    if not st.session_state.messages and not prompt:
        st.info("Upload a PDF in the sidebar and click Index this PDF. Then ask anything below.")

    for m in st.session_state.messages:
        render_message(m, show_debug)

    if prompt:
        user_msg = {"role": "user", "content": prompt}
        render_message(user_msg, show_debug)
        st.session_state.messages.append(user_msg)

        if indexed == 0:
            reply = {"role": "assistant", "kind": "notice", "sources": [], "debug": [],
                     "content": "Nothing is indexed yet. Upload a PDF in the sidebar and click Index this PDF."}
            render_message(reply, show_debug)
            st.session_state.messages.append(reply)
        else:
            with st.chat_message("assistant", avatar="📚"):
                with st.spinner("Searching your notes and writing an answer. Try a puzzle on the right."):
                    try:
                        reply = run_query(prompt)
                    except Exception as e:
                        reply = None
                        st.error(f"The AI request failed: {e}")
            if reply:
                render_message(reply, show_debug)
                st.session_state.messages.append(reply)
