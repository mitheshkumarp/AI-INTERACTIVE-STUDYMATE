import streamlit as st
from ingest import extract_pages, chunk_pages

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

    st.subheader("Chunks")
    for c in chunks:
        with st.expander(f"{c['file']} | Page {c['page']} | {c['chunk_id']}"):
            st.write(c["text"])