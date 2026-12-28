
from pathlib import Path
import os

from dotenv import load_dotenv
from groq import Groq


# Load API key
PROJECT_DIR = Path(__file__).resolve().parents[1]

load_dotenv(PROJECT_DIR / ".env")


def main():

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise RuntimeError("GROQ_API_KEY is missing.")

    client = Groq(api_key=api_key)

    # Test AI connection
    response = client.chat.completions.create(
        model=os.getenv("GROQ_MODEL", "openai/gpt-oss-20b"),
        messages=[
            {
                "role": "user",
                "content": "Reply briefly: DataMind AI is connected successfully."
            }
        ],
        max_completion_tokens=512
    )

    print("AI Connection: SUCCESS")
    print(response.choices[0].message.content)


if __name__ == "__main__":
    main()
