
import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.6-flash")

if not GEMINI_API_KEY:
    raise RuntimeError("GEMINI_API_KEY is missing from .env")

client = genai.Client(api_key=GEMINI_API_KEY)


def ask_gemini(user_message):
    """
    Send a message to Gemini and return its response.
    """

    try:
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=[
                {
                    "role": "user",
                    "parts": [
                        {
                            "text": (
                                "You are Inventro AI, a business "
                                "assistant for Indian retail and "
                                "kirana stores. Give clear, practical "
                                "and concise business advice.\n\n"
                                f"User question: {user_message}"
                            )
                        }
                    ]
                }
            ]
        )

        return response.text

    except Exception as e:
        print("Gemini Error:", str(e))
        return "Sorry, Inventro AI is temporarily unavailable."


if __name__ == "__main__":
    answer = ask_gemini(
        "How can a kirana store improve its inventory management?"
    )

    print("\nInventro AI:")
    print(answer)
