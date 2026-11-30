
import uvicorn


def main() -> None:
    """Launch the NEXUS AI FastAPI application."""
    uvicorn.run(
        "app.main:app",
        host="127.0.0.1",
        port=8000,
    )
