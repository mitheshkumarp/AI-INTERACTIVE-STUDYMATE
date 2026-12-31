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


def generate_summary(pages):
    # Ask Gemini for a clean summary written only from the notes
    notes = notes_text(pages)
    if not notes:
        raise ValueError("No readable text was found in this PDF.")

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


def parse_quiz(text):
    # Turn the model's JSON into a clean list of questions. Bad items are dropped.
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    data = json.loads(text)
    if isinstance(data, dict):
        data = data.get("questions", [])

    questions = []
    for item in data:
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
    notes = notes_text(pages)
    if not notes:
        raise ValueError("No readable text was found in this PDF.")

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

    for _ in range(2):  # one retry if the JSON is broken
        response = generate_with_retry(prompt, json_mode=True)
        try:
            questions = parse_quiz(response.text or "")
        except (json.JSONDecodeError, TypeError):
            continue
        if len(questions) >= 3:
            return questions

    raise ValueError("Could not create a valid quiz. Please try again.")