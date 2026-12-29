# CPG Knowledge Assistant (Agentic RAG)

A personal, local-first RAG assistant for **Consumer Packaged Goods (CPG)** documentation. Ask questions about demand planning, inventory, supply chain, cold chain, quality/food safety, packaging, trade promotions, SKU lifecycle, manufacturing/OEE, and retail execution - and get transparent retrieval with source chunks.

Runs **free locally** without requiring paid LLM API access, using Ollama for inference and on-disk Qdrant for vector storage.

## What it does
- **Agentic RAG (LangGraph)**: a Planner decides if the message needs a document search or can be answered conversationally, then Retriever → LLM reranker → Responder.
- **Grounded answers**: shows reasoning steps and the retrieved source chunks.
- **Domain filter**: restrict retrieval to a CPG category (or search all).
- **Persistent chat history**: SQLite-stored conversations with sidebar load/delete; follow-ups survive backend restarts.
- **Answer feedback**: thumbs up/down saved to SQLite.
- **Multi-format ingestion**: PDF, HTML, TXT, DOCX, PPTX.
- **Free local stack**: Ollama (`llama3.2:3b`, `nomic-embed-text`) + local Qdrant. Guardrails/Langfuse/Logfire are optional.

## Quick start
```bash
# 1) Python env
uv venv --python 3.12 .venv
source .venv/bin/activate
uv pip install -r requirements.txt --python .venv

# 2) Free local models
ollama pull llama3.2:3b
ollama pull nomic-embed-text

# 3) Index the CPG corpus
python -m app.ingestion.processor DATA/cpg --wipe

# 4) Run backend (new terminal)
uvicorn app.main:app --host 127.0.0.1 --port 8010

# 5) Run UI (new terminal)
BACKEND_URL=http://localhost:8010 streamlit run ui/app.py --server.port 8502
```
Open http://localhost:8502.

## Architecture

<img width="1672" height="941" alt="CPG Knowledge Assistant Architecture" src="https://github.com/user-attachments/assets/33a3ef0a-e624-418a-9e69-7c47a06e821c" />


## Configuration
Defaults are already local/free; see `.env.example` if you want to override them:
```env
OPENAI_API_KEY=ollama
OPENAI_BASE_URL=http://localhost:11434/v1
LLM_MODEL=llama3.2:3b
OPENAI_EMBEDDING_MODEL=nomic-embed-text
RERANK_MODEL=llama3.2:3b

QDRANT_PATH=qdrant_storage
QDRANT_COLLECTION=cpg_knowledge

ENABLE_GUARDRAILS=false
BACKEND_URL=http://localhost:8010
```
Point `OPENAI_BASE_URL`/model to any OpenAI-compatible provider and/or set `QDRANT_CLUSTER_ENDPOINT`+`QDRANT_API_KEY` for cloud Qdrant.

## Project layout
```text
app/
  main.py                 FastAPI API (/query, /history, /feedback)
  config.py               Settings
  agents/graph.py         LangGraph workflow (planner/retriever/responder)
  agents/nodes/           Planner, retriever, responder
  gateway/client.py       LLM gateway (OpenAI-compatible)
  services/retrieval/     Embeddings, Qdrant search, reranker
  services/history.py     SQLite chat history & feedback
  ingestion/              Document parsing, chunking, indexing
  guardrails/             Optional NeMo Guardrails (off by default)
ui/app.py                 Streamlit chat UI
DATA/cpg/                 CPG playbook corpus
tests/test_health.py      Basic health test
.env.example              Optional config reference
```

## Add your own documents
Drop PDF/HTML/TXT/DOCX/PPTX files into `DATA/cpg/` and re-run ingestion:
```bash
python -m app.ingestion.processor DATA/cpg --wipe
```

## API
```bash
curl -X POST http://localhost:8010/query \
  -H "Content-Type: application/json" \
  -d '{"q":"How is safety stock calculated?","thread_id":"demo","domain":"Inventory"}'
```

## Notes
- Stop the backend before re-ingesting with local Qdrant (file lock).
- Langfuse/Logfire are optional; leave keys unset to run fully offline.
- To enable NeMo Guardrails (`ENABLE_GUARDRAILS=true`), install `nemoguardrails` separately.
