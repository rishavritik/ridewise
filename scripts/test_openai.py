
import os

from dotenv import load_dotenv
from openai import OpenAI, OpenAIError

load_dotenv()

api_key = os.getenv("OPENAI_API_KEY")
model = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")

if not api_key:
    print("ERROR: OPENAI_API_KEY was not loaded.")
    raise SystemExit(1)

print("API key loaded: Yes")
print("Model configured:", model)

try:
    client = OpenAI(api_key=api_key)

    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "user", "content": "Reply with: API connection successful"}
        ],
        max_completion_tokens=1000,
    )

    print("\nSUCCESS:")
    print(response.choices[0].message.content)

except OpenAIError as exc:
    print("\nOPENAI API ERROR")
    print("Error type:", type(exc).__name__)
    print("HTTP status:", getattr(exc, "status_code", None))
    print("Error code:", getattr(exc, "code", None))
    print("Error message:", str(exc))
