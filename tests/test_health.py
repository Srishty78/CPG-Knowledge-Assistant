import os

# The application builds its graph during import, so CI needs placeholder
# credentials even though this health test never calls an LLM or Qdrant.
os.environ.setdefault("OPENAI_API_KEY", "ollama")
os.environ.setdefault("OPENAI_BASE_URL", "http://localhost:11434/v1")
os.environ.setdefault("QDRANT_PATH", ":memory:")
os.environ.setdefault("LOGFIRE_IGNORE_NO_CONFIG", "1")

from fastapi.testclient import TestClient

from app.main import app


def test_home_route():
    client = TestClient(app)
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["message"] == "CPG Agentic RAG API is live."
