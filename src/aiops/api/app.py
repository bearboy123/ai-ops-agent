"""FastAPI entry point for the AI Ops Agent."""

from fastapi import FastAPI

app = FastAPI(title="AI Ops Agent")


@app.get("/health")
def health() -> dict[str, str]:
    """Return the service health status."""
    return {"status": "ok"}