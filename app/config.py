import os

from dotenv import load_dotenv

# Load environment variables
load_dotenv()


def _set_env_if_present(name: str) -> None:
    value = os.getenv(name)
    if value:
        os.environ[name] = value


class Settings:
    # --- OPENAI-COMPATIBLE API (LLM + EMBEDDINGS) ---
    # Defaults target local Ollama (free). For Ollama the key is not validated.
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "ollama")
    OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "http://localhost:11434/v1")
    LLM_MODEL = os.getenv("LLM_MODEL", "llama3.2:3b")
    OPENAI_EMBEDDING_MODEL = os.getenv("OPENAI_EMBEDDING_MODEL", "nomic-embed-text")
    GUARDRAIL_MODEL = os.getenv("GUARDRAIL_MODEL", os.getenv("LLM_MODEL", "llama3.2:3b"))

    # --- VECTOR DB (QDRANT) ---
    # If QDRANT_URL is unset, a local on-disk Qdrant store is used (free).
    QDRANT_URL = os.getenv("QDRANT_CLUSTER_ENDPOINT") or os.getenv("QDRANT_URL")
    QDRANT_API_KEY = os.getenv("QDRANT_API_KEY")
    QDRANT_PATH = os.getenv("QDRANT_PATH", "qdrant_storage")
    QDRANT_COLLECTION = os.getenv("QDRANT_COLLECTION", "cpg_knowledge")

    _set_env_if_present("LANGFUSE_SECRET_KEY")
    _set_env_if_present("LANGFUSE_PUBLIC_KEY")
    _set_env_if_present("LANGFUSE_BASE_URL")


settings = Settings()
