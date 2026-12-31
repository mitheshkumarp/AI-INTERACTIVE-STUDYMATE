# AI-INTERACTIVE-STUDYMATE

AI StudyMate is a document Q&A and learning companion. Upload a study PDF, ask questions with page citations, get a summary, take a quiz and track your weak topics.

## Features
- **Grounded Q&A:** answers come only from the uploaded PDF and show the source page. Otherwise the app replies "Sorry, this is not in the uploaded notes."
- **Summary:** overview, key points with page numbers and quick revision notes.
- **Quiz:** multiple-choice questions generated from the PDF, with scores and explanations.
- **Progress tracking:** quiz scores and weak topics (under 60%) saved in SQLite.

## How it works
1. PyMuPDF extracts the text page by page.
2. The text is split into overlapping chunks that never cross a page.
3. MiniLM turns each chunk into an embedding, stored in ChromaDB with its file name and page.
4. A question retrieves the closest chunks. Chunks that are too far away are dropped.
5. Gemini answers using only the remaining chunks.

## Tech stack
Python 3.12, Streamlit, PyMuPDF, sentence-transformers (MiniLM), ChromaDB, Gemini API, SQLite

## Setup (Windows)
```
git clone https://github.com/mitheshkumarp/AI-INTERACTIVE-STUDYMATE.git
cd AI-INTERACTIVE-STUDYMATE
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```
Add your Gemini API key to `.env`, then run:
```
streamlit run app.py
```

## Testing
```
python test_live.py path\to\your_notes.pdf "a question the PDF answers" "an unrelated question"
```
All 6 checks (processing, PDF question, off-topic question, summary, quiz, SQLite) passed on a 10-page PDF.

## Project files
| File | Purpose |
|---|---|
| `app.py` | Streamlit interface |
| `ingest.py` | PDF extraction, chunking, vector storage |
| `retrieval.py` | Search and distance filter |
| `llm.py` | Gemini calls for Q&A |
| `learning.py` | Summary and quiz |
| `progress.py` | SQLite scores and weak topics |

## Limitations and next steps
- Scanned PDFs without text are not supported.
- Planned: flashcards, short-answer questions, topic-wise summaries and simple explanations.

## Author
Mithesh Kumar