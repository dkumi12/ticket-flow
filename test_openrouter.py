"""Minimal Amazon Bedrock Converse API connection test."""

import os

from dotenv import load_dotenv
from langchain_openrouter import ChatOpenRouter


load_dotenv()

API_KEY = os.getenv("OPENROUTER_API_KEY")
MODEL_ID = os.getenv(
    "OPENROUTER_MODEL_ID",
    "openai/gpt-4o-mini",
)


def main() -> None:
    if not API_KEY:
        raise ValueError(
            "OPENROUTER_API_KEY was not found in the .env file."
        )
    model = ChatOpenRouter(
        model=MODEL_ID,
        api_key=API_KEY,
        temperature=0,
        max_tokens=20,
    )
    
    response = model.invoke(
        "Reply with exactly two words: Connection confirmed"
    )

    print("OpenRouter connection successful.")
    print(f"Model: {MODEL_ID}")
    print(f"Response: {response.content}")
    

if __name__ == "__main__":
    main()

