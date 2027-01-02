# AI StudyMate

AI StudyMate is a document Q&A and learning companion. Upload your study PDF, ask questions and get answers with the page they came from, then generate a summary, practise with a quiz and track your weak topics.

Answers come only from the uploaded notes. If the PDF does not contain the answer, the app replies: "Sorry, this is not in the uploaded notes."

## Features

- **Chat Q&A:** answers written only from your PDF, with the file name and page number, and a Source box showing the supporting text
- **Summary:** a whole-document summary (overview, key points with page numbers, quick revision), or a topic-wise summary with a card for each topic
- **Quiz:** multiple-choice questions created from your PDF, with scoring and an explanation for every answer
- **Flashcards:** revision cards with a question on the front and the answer on the back. Flip, go through the deck, mark "Got it" or "Review again", and re-study the missed cards
- **Progress dashboard:** quiz scores over time, accuracy by topic and weak topics, saved locally in SQLite
- **Study settings:** Focus mode, break reminders (every 25 or 45 minutes) and an optional lava background
- **Light and dark themes** designed for long study sessions (top right menu, then Settings)

**Planned:** short-answer questions and a simple-explanation mode.

## How it works

```
Interface -> PDF extraction -> Chunking -> Embeddings -> Vector storage
          -> Retrieval -> LLM -> Learning features -> Progress storage
```

1. The PDF is read page by page and split into chunks that never cross a page.
2. Each chunk is turned into an embedding and saved in ChromaDB with its file name and page.
3. A question is matched to the closest chunks. If none is close enough, the app says the answer is not in the notes.
4. Gemini writes the answer using only those chunks, and the app shows the pages it used.
5. The summaries, quiz and flashcards are generated from the text of the PDF, and quiz results are saved in SQLite.

## Tech stack

Python 3.12, Streamlit, PyMuPDF, sentence-transformers (MiniLM), ChromaDB, Gemini API, SQLite

## Project structure

| File | Purpose |
|---|---|
| `AI_StudyMate.py` | Streamlit interface (the file you run) |
| `ingest.py` | PDF extraction, chunking, embeddings and ChromaDB storage |
| `retrieval.py` | Searching the vector store |
| `llm.py` | Gemini calls and the grounded Q&A prompt |
| `learning.py` | Summaries, quiz and flashcard generation |
| `progress.py` | SQLite scores and weak topics |
| `puzzles.py` | Puzzles for the "Brain break" box |
| `lava.py`, `assets/` | Optional lava background |
| `test_live.py` | Checks the whole backend with your Gemini key |
| `.streamlit/config.toml` | App theme (light and dark) |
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
   streamlit run AI_StudyMate.py
   ```

## Usage

1. Upload a PDF in the sidebar and click **Process document**.
2. Ask questions in the **Chat** tab. The Source box shows the supporting page.
3. Use the **Summary** tab (whole document or by topic), the **Quiz** tab and the **Flashcards** tab.
4. Open **Progress** to see your scores and weak topics.

## Testing

To check the whole backend with your key:

```
python test_live.py sample_pdfs/your_notes.pdf
```

It tests processing, a question the PDF answers, an unrelated question, the summary, the quiz, flashcards, topic-wise summaries and SQLite saving, and prints PASS or FAIL for each step.

## Limitations

- Scanned PDFs without text are not supported yet.
- The summaries, quiz and flashcards use up to about 30,000 characters of the PDF.
- The free Gemini tier has rate limits, so busy periods can slow or delay answers.

## Author

Mithesh Kumar