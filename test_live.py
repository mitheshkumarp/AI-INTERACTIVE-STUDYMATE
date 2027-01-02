# Quick check of the whole backend with the real Gemini key.
# Usage: python test_live.py path/to/notes.pdf "a question the PDF answers" "an unrelated question"
import os
import sys

import progress
from ingest import extract_pages, chunk_pages, store_chunks
from learning import generate_summary, generate_quiz, generate_flashcards, generate_topic_summaries
from llm import answer_question, NOT_AVAILABLE
from retrieval import search, relevant_hits

pdf_path = sys.argv[1] if len(sys.argv) > 1 else "sample_pdfs/IT_Operations_Study_Notes.pdf"
good_question = sys.argv[2] if len(sys.argv) > 2 else "What are the five FSMO roles?"
off_question = sys.argv[3] if len(sys.argv) > 3 else "Who won the 2011 cricket world cup?"

results = []


def check(name, func):
    # Run one step. Print PASS or FAIL and keep going either way.
    try:
        detail = func()
        print(f"PASS  {name}: {detail}")
        results.append(True)
    except Exception as e:
        print(f"FAIL  {name}: {type(e).__name__}: {e}")
        results.append(False)


state = {}


def step_process():
    name = os.path.basename(pdf_path)
    with open(pdf_path, "rb") as f:
        pages = extract_pages(f.read(), name)
    chunks = chunk_pages(pages)
    store_chunks(chunks)
    state.update(name=name, pages=pages)
    return f"{len(pages)} pages, {len(chunks)} chunks stored"


def step_answer():
    hits = relevant_hits(search(good_question, file_name=state["name"]))
    if not hits:
        raise RuntimeError("no chunk was close enough (try raising MAX_DISTANCE in retrieval.py)")
    answer, used = answer_question(good_question, hits)
    if answer == NOT_AVAILABLE:
        raise RuntimeError("the model said not available for a question the PDF should answer")
    return f"pages {used or [h['page'] for h in hits]} | {answer[:80]!r}"


def step_off_topic():
    hits = relevant_hits(search(off_question, file_name=state["name"]))
    if not hits:
        return "blocked by the distance filter (good)"
    answer, _ = answer_question(off_question, hits)
    if answer != NOT_AVAILABLE:
        raise RuntimeError(f"it answered an unrelated question: {answer[:60]!r}")
    return "model replied not available (good)"


def step_summary():
    text = generate_summary(state["pages"])
    if len(text) < 80:
        raise RuntimeError(f"summary is too short: {text!r}")
    return f"{len(text)} characters, starts with {text[:40]!r}"


def step_quiz():
    quiz = generate_quiz(state["pages"])
    for q in quiz:
        assert len(q["options"]) == 4 and q["answer"] in q["options"]
    state["quiz"] = quiz
    return f"{len(quiz)} valid questions, topics: {sorted({q['topic'] for q in quiz})}"


def step_flashcards():
    cards = generate_flashcards(state["pages"])
    for c in cards:
        assert c["front"] and c["back"]
    state["cards"] = cards
    with_page = sum(1 for c in cards if c["page"])
    return f"{len(cards)} cards, {with_page} with a page number, first: {cards[0]['front'][:50]!r}"


def step_topics():
    topics = generate_topic_summaries(state["pages"])
    for t in topics:
        assert t["topic"] and t["summary"]
    return f"{len(topics)} topics: {[t['topic'] for t in topics]}"


def step_progress():
    progress.DB_PATH = "test_progress.db"
    progress.init_db()
    rows = [{"topic": q["topic"], "question": q["question"], "correct": i % 2 == 0}
            for i, q in enumerate(state["quiz"])]
    progress.save_attempt(state["name"], rows)
    scores = progress.get_scores()
    topics = progress.get_topics()
    os.remove("test_progress.db")
    return f"{len(scores)} attempt saved, {len(topics)} topics read back"


check("1 process PDF", step_process)
check("2 question the PDF answers", step_answer)
check("3 unrelated question", step_off_topic)
check("4 summary", step_summary)
check("5 quiz", step_quiz)
check("6 flashcards", step_flashcards)
check("7 topic-wise summaries", step_topics)
if "quiz" in state:
    check("8 SQLite progress", step_progress)

print()
print(f"{sum(results)} of {len(results)} steps passed")