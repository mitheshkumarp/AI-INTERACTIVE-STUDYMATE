import streamlit as st
from ingest import extract_pages

st.set_page_config(page_title="AI StudyMate", page_icon="📚")

st.title("📚 AI StudyMate")
st.write("Upload your study PDF to get started.")

uploaded_file = st.file_uploader("Choose a PDF file", type="pdf")

if uploaded_file is not None:
    st.success(f"Uploaded: {uploaded_file.name}")

    pages = extract_pages(uploaded_file.getvalue(), uploaded_file.name)
    st.write(f"Total pages: {len(pages)}")

    for item in pages:
        with st.expander(f"Page {item['page']}"):
            if item["text"]:
                st.write(item["text"])
            else:
                st.warning("No text found on this page (it may be a scanned image).")