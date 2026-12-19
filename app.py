import streamlit as st
from ingest import extract_pages, chunk_pages, store_chunks
from retrieval import search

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

    with st.expander("View chunks"):
        for c in chunks:
            st.markdown(f"**{c['file']} | Page {c['page']} | {c['chunk_id']}**")
            st.write(c["text"])

st.divider()
st.subheader("Search your PDFs")
question = st.text_input("Ask a question about your material")

if question:
    hits = search(question)
    if not hits:
        st.info("Nothing is indexed yet. Upload a PDF and click 'Index this PDF'.")
    for h in hits:
        st.markdown(f"**{h['file']} | Page {h['page']}** (distance {h['distance']:.2f})")
        st.write(h["text"])