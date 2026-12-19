import os
from dotenv import load_dotenv
from google import genai

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

if not api_key or api_key == "your_key_here":
    raise SystemExit("API key missing. Add it to .env")

client = genai.Client(api_key=api_key)

MODEL = "gemini-3.5-flash-lite"

try:
    response = client.models.generate_content(
        model=MODEL,
        contents="Explain what a PDF is in one simple sentence.",
    )
    print("AI reply:", response.text)
except Exception as e:
    print("Something went wrong:", e)