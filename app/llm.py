
import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_ollama import ChatOllama


BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env")


def generate_response(prompt: str) -> str:
    """
    Generate a response using the local Ollama model.
    """

    if os.getenv(
        "NEXUS_AI_OFFLINE_MODE",
        "false"
    ).lower() == "true":
        raise RuntimeError(
            "Offline mode is enabled. LLM inference is disabled."
        )

    model_name = os.getenv(
        "OLLAMA_MODEL",
        "llama3.2:1b"
    )

    try:
        print(
            f"NEXUS AI: Generating response using "
            f"Ollama ({model_name})..."
        )

        model = ChatOllama(
            model=model_name,
            temperature=0
        )

        response = model.invoke(prompt)

        if not response.content:
            raise ValueError(
                "Ollama returned an empty response."
            )

        if not isinstance(response.content, str):
            raise ValueError(
                "Ollama returned an unexpected response format."
            )

        print(
            "NEXUS AI: Ollama response generated successfully."
        )

        return response.content

    except Exception as error:
        raise RuntimeError(
            f"Ollama inference failed: {error}"
        ) from error
