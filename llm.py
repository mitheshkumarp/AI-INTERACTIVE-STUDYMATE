import os
import re
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

MODELS = ["gemini-3.5-flash-lite", "gemini-3.5-flash"]
NOT_AVAILABLE = "Sorry, this is not in the uploaded notes."

_client = None


def get_client():
    # Create the Gemini client once and reuse it
    global _client
    if _client is None:
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key or api_key == "your_key_here":
            raise RuntimeError("GEMINI_API_KEY is missing. Add it to .env")
        _client = genai.Client(api_key=api_key)
    return _client


def generate_with_retry(prompt, json_mode=False):
    # Call Gemini. If Google says it is busy, wait and try again, then try the backup model.
    config = None
    if json_mode:
        config = types.GenerateContentConfig(response_mime_type="application/json")

    last_error = None
    for model in MODELS:
        for attempt in range(2):
            started = time.perf_counter()
            try:
                result = get_client().models.generate_content(
                    model=model, contents=prompt, config=config
                )
                took = time.perf_counter() - started
                print(f"[llm] {model} attempt {attempt + 1} took {took:.1f}s")
                return result
            except Exception as e:
                took = time.perf_counter() - started
                print(f"[llm] {model} attempt {attempt + 1} failed after {took:.1f}s")
                last_error = e
                message = str(e)
                busy = "503" in message or "UNAVAILABLE" in message or "429" in message
                if not busy:
                    raise
                time.sleep(1.5)
    raise last_error


def answer_question(question, hits):
    # Answer using ONLY the retrieved chunks. Returns (answer, pages_used)
    context = "\n\n".join(
        f"[Source: {h['file']}, page {h['page']}]\n{h['text']}" for h in hits
    )

    rules = [
        "You are a study assistant. Answer the question using ONLY the context below.",
        "",
        "Rules:",
        "- Do not use any outside knowledge.",
        "- If the context does not contain the answer, reply with exactly: NOT_AVAILABLE",
        "- Explain in simple, clear language.",
        "- Keep the answer short: at most about 120 words, or a short list, unless the question asks for detail.",
        '- Do not start with phrases like "Based on the context". Answer directly.',
        "- If the context gives specific values or numbers (such as defaults or limits), include them.",
        "- If the context says different things about the same point, mention both.",
        "- On the very last line write PAGES: followed by the page numbers you actually used, separated by commas. Example: PAGES: 8, 2",
        "",
        "Context:",
        context,
        "",
        f"Question: {question}",
    ]
    prompt = "\n".join(rules)

    response = generate_with_retry(prompt)
    text = (response.text or "").strip()

    if "NOT_AVAILABLE" in text:
        return NOT_AVAILABLE, []

    pages = []
    match = re.search(r"PAGES:\s*([0-9,\s]*)\s*$", text)
    if match:
        pages = [int(p) for p in re.findall(r"\d+", match.group(1))]
        text = text[: match.start()].strip()

    return text, pages