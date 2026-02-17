import os
import time
from google import genai
from dotenv import load_dotenv

load_dotenv()

def get_gemini_client():
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise RuntimeError("GOOGLE_API_KEY not found in environment")

    return genai.Client(api_key=api_key)


def run_gemini_request(client, model_name, parts, retries=3, delay=2):
    last_error = None

    for attempt in range(retries):
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=parts
            )
            if response and response.text:
                return response.text.strip()
        except Exception as e:
            last_error = e
            time.sleep(delay)

    raise RuntimeError(f"Gemini request failed: {last_error}")
