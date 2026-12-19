import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

MODEL = "gemini-3.5-flash-lite"
NOT_AVAILABLE = "This information is not available in the uploaded material."

_client = None


def get_client():
    """Create the Gemini client once and reuse it."""
    global _client
    if _client is None:
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key or api_key == "your_key_here":
            raise RuntimeError("GEMINI_API_KEY is missing. Add it to .env")
        _client = genai.Client(api_key=api_key)
    return _client


def answer_question(question, hits):
    """Answer using ONLY the retrieved chunks."""
    context = "\n\n".join(
        f"[Source: {h['file']}, page {h['page']}]\n{h['text']}" for h in hits
    )
    prompt = f"""You are a study assistant. Answer the question using ONLY the context below.

Rules:
- Do not use any outside knowledge.
- If the context does not contain the answer, reply with exactly: NOT_AVAILABLE
- Explain in simple, clear language.
- Do not start with phrases like "Based on the context". Answer directly.

Context:
{context}

Question: {question}"""

    response = get_client().models.generate_content(model=MODEL, contents=prompt)
    text = (response.text or "").strip()

    if "NOT_AVAILABLE" in text:
        return NOT_AVAILABLE
    return text