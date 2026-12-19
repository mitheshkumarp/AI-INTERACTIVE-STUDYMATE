import pymupdf  # PyMuPDF


def extract_pages(pdf_bytes, file_name):
    """Read a PDF and return a list with one entry per page.
    Each entry keeps the file name, page number and text."""
    pages = []
    doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    for page_number, page in enumerate(doc, start=1):
        text = page.get_text().strip()
        pages.append({
            "file": file_name,
            "page": page_number,
            "text": text,
        })
    doc.close()
    return pages