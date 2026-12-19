import streamlit as st
from ingest import extract_pages, chunk_pages, store_chunks
from retrieval import search, relevant_hits
from llm import answer_question, NOT_AVAILABLE

st.set_page_config(page_title="AI StudyMate", page_icon="📚")

st.title("📚 AI StudyMate")
st.write("Upload your study PDF to get started.")

uploaded_file = st.file_uploader("Choose a PDF file", type="pdf")

if uploaded_file is not None:
    st.success(f"Uploaded: {uploaded_file.name}")

    pages = extract_pages(uploaded_file.getvalue(), uploaded_file.name)
    chunks = chunk_pages(pages)

    col1, col2 = st.columns(2)
    col1.metric("Pages", len(pages))
    col2.metric("Chunks", len(chunks))

    if st.button("Index this PDF"):
        with st.spinner("Creating embeddings and saving..."):
            saved = store_chunks(chunks)
        st.success(f"Saved {saved} chunks to the search index.")

st.divider()
st.subheader("Ask a question")
question = st.text_input("Ask about your uploaded material")

if st.button("Get answer") and question:
    hits = search(question)
    good = relevant_hits(hits)

    with st.expander("Debug: distances", expanded=True):
        for h in hits:
            st.write(f"{h['file']} | page {h['page']} | distance {h['distance']:.2f}")

    if not good:
        st.warning(NOT_AVAILABLE)
    else:
        with st.spinner("Thinking..."):
            try:
                answer, used_pages = answer_question(question, good)
            except Exception as e:
                answer, used_pages = None, []
                st.error(f"The AI request failed: {e}")

        if answer == NOT_AVAILABLE:
            st.warning(answer)
        elif answer:
            st.markdown("### Answer")
            st.write(answer)
            st.markdown("### Sources")
            shown = [h for h in good if h["page"] in used_pages] or good
            seen = set()
            for h in shown:
                key = (h["file"], h["page"])
                if key not in seen:
                    seen.add(key)
                    st.write(f"📄 {h['file']}, page {h['page']}")