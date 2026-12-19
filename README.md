# AI-INTERACTIVE-STUDYMATE

AI StudyMate is a document Q&A and learning companion. Upload your study PDFs, ask questions and get answers with file name and page citations, then practise with quizzes and flashcards and track your weak topics.

Answers come only from the uploaded material. If the PDF does not contain the answer, the app says so instead of guessing.

## Tech stack
Python, Streamlit, PyMuPDF, sentence-transformers, ChromaDB, Gemini API, SQLite

## Setup
1. Clone the repository
2. Create and activate a virtual environment: `python -m venv venv`, then `venv\Scripts\activate`
3. Install dependencies: `pip install -r requirements.txt`
4. Copy `.env.example` to `.env` and add your Gemini API key
5. Run the app: `streamlit run app.py`

## Status
Planning stage. Development starts after the first review.

## Author
Mithesh Kumar
