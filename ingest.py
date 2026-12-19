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
def chunk_pages(pages, chunk_size=800, overlap=100):
    """Split each page's text into smaller chunks.
    A chunk never crosses a page, so its page number stays correct."""
    chunks = []
    for item in pages:
        text = item["text"]
        if not text:
            continue  # skip pages with no text

        start = 0
        number = 0
        while start < len(text):
            end = min(start + chunk_size, len(text))

            # try to end at a line break or sentence end, not mid-sentence
            if end < len(text):
                cut = max(text.rfind("\n", start, end), text.rfind(". ", start, end))
                if cut > start + chunk_size // 2:
                    end = cut + 1

            piece = text[start:end].strip()
            if piece:
                number += 1
                chunks.append({
                    "chunk_id": f"{item['file']}-p{item['page']}-c{number}",
                    "file": item["file"],
                    "page": item["page"],
                    "text": piece,
                })

            if end >= len(text):
                break
            start = end - overlap  # step back so chunks overlap

    return chunks