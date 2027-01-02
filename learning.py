import json
import random
import re

from llm import generate_with_retry

MAX_CHARS = 30000  # how much of the PDF we send to the model


def notes_text(pages, max_chars=MAX_CHARS):
    # Join the pages into one text with [Page N] markers.
    # If the PDF is long, every page gets an equal share so the whole document is covered.
    with_text = [p for p in pages if p["text"].strip()]
    if not with_text:
        return ""

    total = sum(len(p["text"]) for p in with_text)
    budget = None if total <= max_chars else max_chars // len(with_text)

    parts = []
    for p in with_text:
        text = p["text"].strip()
        if budget:
            text = text[:budget]
        parts.append(f"[Page {p['page']}]\n{text}")
    return "\n\n".join(parts)


def load_list(text):
    # Turn the model's JSON text into a Python list. Accepts a list or {"key": [...]}.
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    data = json.loads(text)
    if isinstance(data, dict):
        data = next((v for v in data.values() if isinstance(v, list)), [])
    if not isinstance(data, list):
        raise TypeError("expected a list")
    return data


def ask_for_list(prompt, parse, minimum):
    # Ask Gemini for JSON, clean it with parse, and try once more if it is broken or too short
    for _ in range(2):
        response = generate_with_retry(prompt, json_mode=True)
        try:
            items = parse(response.text or "")
        except (json.JSONDecodeError, TypeError):
            continue
        if len(items) >= minimum:
            return items
    raise ValueError("Could not create valid results. Please try again.")


def require_notes(pages):
    notes = notes_text(pages)
    if not notes:
        raise ValueError("No readable text was found in this PDF.")
    return notes


# ---------- Summary ----------
def generate_summary(pages):
    # Ask Gemini for a clean summary written only from the notes
    notes = require_notes(pages)

    prompt = f"""You are a study assistant. Summarise the notes below using ONLY the notes.

Write in simple language, in markdown, with exactly these parts:
## Overview
2 to 3 sentences about what the notes cover.
## Key points
5 to 8 bullet points. End each bullet with the page, like (p. 4).
## Quick revision
3 to 5 short bullets with the facts, definitions or numbers worth remembering.

Keep the whole summary under 300 words. Do not use outside knowledge.

Notes:
{notes}"""

    response = generate_with_retry(prompt)
    return (response.text or "").strip()


# ---------- Topic-wise summaries ----------
def parse_topics(text):
    topics = []
    for item in load_list(text):
        try:
            topic = str(item["topic"]).strip()
            summary = str(item["summary"]).strip()
        except (KeyError, TypeError):
            continue
        if not topic or not summary:
            continue

        points = item.get("key_points") or []
        if not isinstance(points, list):
            points = []
        topics.append({
            "topic": topic,
            "summary": summary,
            "key_points": [str(p).strip() for p in points if str(p).strip()][:4],
            "pages": str(item.get("pages") or "").strip(),
        })
    return topics


def generate_topic_summaries(pages):
    # Ask Gemini to split the notes into their main topics and summarise each one
    notes = require_notes(pages)

    prompt = f"""You are a study assistant. Split the notes below into their main topics and summarise each topic, using ONLY the notes.

Rules:
- Find 4 to 8 topics, in the order they appear in the notes.
- "topic" is a short name (2 to 5 words).
- "summary" is 2 to 3 simple sentences.
- "key_points" is a list of 3 short bullets with facts, definitions or numbers to remember.
- "pages" is where the topic appears, like "4" or "4-6", taken from the [Page N] markers.
- Do not use outside knowledge.

Return ONLY a JSON list. Each item has the keys: topic, summary, key_points, pages.

Notes:
{notes}"""

    return ask_for_list(prompt, parse_topics, minimum=2)


# ---------- Quiz ----------
def parse_quiz(text):
    # Turn the model's JSON into a clean list of questions. Bad items are dropped.
    questions = []
    for item in load_list(text):
        try:
            question = str(item["question"]).strip()
            options = [str(o).strip() for o in item["options"]]
            answer = str(item["answer"]).strip()
        except (KeyError, TypeError):
            continue

        if not question or len(options) != 4 or len(set(options)) != 4 or answer not in options:
            continue

        random.shuffle(options)  # so the right answer is not always first
        questions.append({
            "question": question,
            "options": options,
            "answer": answer,
            "topic": str(item.get("topic") or "General").strip(),
            "explanation": str(item.get("explanation") or "").strip(),
        })
    return questions


def generate_quiz(pages, count=5):
    # Ask Gemini for multiple-choice questions based only on the notes
    notes = require_notes(pages)

    prompt = f"""You are a teacher. Create {count} multiple-choice questions using ONLY the notes below.

Rules:
- Each question has exactly 4 options and exactly one correct option.
- "answer" must be copied exactly from one of the options.
- "topic" is a short topic name (2 to 4 words) taken from the notes.
- "explanation" is one sentence from the notes that shows why the answer is right.
- Do not use outside knowledge.

Return ONLY a JSON list. Each item has the keys: question, options, answer, topic, explanation.

Notes:
{notes}"""

    return ask_for_list(prompt, parse_quiz, minimum=3)


# ---------- Flashcards ----------
def parse_flashcards(text):
    cards, seen = [], set()
    for item in load_list(text):
        try:
            front = str(item["front"]).strip()
            back = str(item["back"]).strip()
        except (KeyError, TypeError):
            continue
        if not front or not back or front.lower() in seen:
            continue
        seen.add(front.lower())

        page = item.get("page")
        cards.append({
            "front": front,
            "back": back,
            "topic": str(item.get("topic") or "General").strip(),
            "page": page if isinstance(page, int) else None,
        })
    return cards


def generate_flashcards(pages, count=8):
    # Ask Gemini for revision cards: a question or term on the front, a short answer on the back
    notes = require_notes(pages)

    prompt = f"""You are a study assistant. Create {count} revision flashcards using ONLY the notes below.

Rules:
- "front" is a short question or a term to recall.
- "back" is a short answer, at most 2 sentences.
- "topic" is a short topic name (2 to 4 words) taken from the notes.
- "page" is the page number (a whole number) from the [Page N] markers where the answer is.
- Cover different parts of the notes. Do not use outside knowledge.

Return ONLY a JSON list. Each item has the keys: front, back, topic, page.

Notes:
{notes}"""

    return ask_for_list(prompt, parse_flashcards, minimum=3)