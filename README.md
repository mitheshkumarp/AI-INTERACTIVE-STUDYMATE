# AI StudyMate

AI StudyMate is a document Q&A and learning companion. Upload your study PDFs, ask questions, and get answers with the file name and page number of the source. Quizzes, summaries and progress tracking are being added on top.

Answers come only from the uploaded material. If the PDF does not contain the answer, the app says so instead of guessing.

## Features

**Working now**
- PDF upload and text extraction with page numbers (PyMuPDF)
- Page-safe chunking, so every chunk keeps its page number
- Embeddings (MiniLM) stored in ChromaDB, with search by meaning
- Grounded Q&A with Gemini, with file name and page citations
- "Not available" reply for questions the PDF cannot answer
- Streamlit interface with four tabs: Chat, Summary, Quiz and Progress

**Placeholder data for now (backend coming next)**
- Summary tab
- Quiz tab with score display
- Progress dashboard with weak topics

**Planned**
- Topic-wise summaries and simple explanations from the PDF
- MCQ, short-answer questions and flashcards
- Saving quiz scores in SQLite and mapping mistakes to topics

## How it works

```
Interface -> PDF extraction -> Chunking -> Embeddings -> Vector storage
          -> Retrieval -> LLM -> Learning features -> Progress storage
```

1. The PDF is read page by page and split into chunks that never cross a page.
2. Each chunk is turned into an embedding and saved in ChromaDB with its file name and page.
3. A question is matched to the closest chunks. If none is close enough, the app answers "not available".
4. Gemini writes the answer using only those chunks, and the app shows the pages it used.

## Tech stack

Python 3.12, Streamlit, PyMuPDF, sentence-transformers (MiniLM), ChromaDB, Gemini API, SQLite (planned)

## Project structure

| File | Purpose |
|---|---|
| `app.py` | Streamlit interface |
| `ingest.py` | PDF extraction, chunking, embeddings and ChromaDB storage |
| `retrieval.py` | Searching the vector store |
| `llm.py` | Gemini calls and the grounded prompt |
| `puzzles.py` | Small puzzles for the "Brain break" box |
| `learning.py` | Summaries, quizzes and flashcards (planned) |
| `progress.py` | SQLite scores and weak topics (planned) |
| `test_gemini.py` | Checks that the Gemini key works |
| `.streamlit/config.toml` | App theme |
| `tests/`, `docs/`, `sample_pdfs/` | Test cases, documents and sample files |

## Setup

1. Clone the repository and open the folder.
2. Create and activate a virtual environment (Python 3.12 is recommended):
   ```
   py -3.12 -m venv .venv
   .venv\Scripts\activate
   ```
   If PowerShell blocks the activation script, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.
3. Install the dependencies:
   ```
   pip install -r requirements.txt
   ```
4. Copy `.env.example` to `.env` and add your own Gemini API key:
   ```
   GEMINI_API_KEY=your_key_here
   ```
   Never commit the `.env` file.
5. Run the app:
   ```
   streamlit run app.py
   ```

## Usage

1. Upload a PDF in the sidebar and click **Process document**.
2. Ask a question in the Chat tab. The Source box shows the supporting page.
3. Open the Summary, Quiz and Progress tabs to see the layout.

The interface currently runs in placeholder mode, so answers and scores are sample data. To use the real pipeline, set `USE_REAL_BACKEND = True` at the top of `app.py`. This connects document processing and chat to `ingest.py`, `retrieval.py` and `llm.py`.

## Status

Backend (extraction, chunking, embeddings, retrieval, grounded Q&A) is working. The full interface is built with placeholder data, and connecting it to the backend is the next step.

## Author

Mithesh Kumar