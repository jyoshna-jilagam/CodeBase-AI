# CodeBase AI — Repository Intelligence Copilot
Ask natural-language questions about any public GitHub repository and get answers grounded in retrieved code, with validated `file:line` citations.

## Problem
Understanding an unfamiliar codebase is slow, and generic chatbots hallucinate files and functions. CodeBase AI answers only from retrieved evidence and verifies every citation.

## Features
Secure shallow-clone ingestion · Python AST chunking (functions, async, classes, methods, imports, docstrings) · Markdown heading chunks · BGE embeddings + FAISS · BM25 · Reciprocal Rank Fusion · Cross-Encoder reranking · Grounded OpenRouter LLM · citation validation · FastAPI · Streamlit dark UI · tests + evaluation.

## Architecture
```mermaid
flowchart LR
  U[GitHub URL] --> V[URL validation] --> G[Shallow clone] --> S[File filter] --> P[AST/Markdown chunker]
  P --> E[Embeddings] --> F[(FAISS)]
  P --> B[(BM25)]
  Q[Question] --> F & B --> R[RRF fusion] --> X[Cross-Encoder rerank] --> L[LLM grounded answer] --> C[Citation validator] --> UI[Streamlit]
  API[FastAPI] --- UI
```

## Stack
Python 3.11, sentence-transformers (BAAI/bge-small-en-v1.5; ms-marco MiniLM cross-encoder), FAISS, rank-bm25, FastAPI, Pydantic, Streamlit, JSON/JSONL metadata, pytest.

## Workflow
Index: validate URL, clone, filter files, chunk, embed, build FAISS and BM25. Query: hybrid retrieve (RRF), rerank, LLM answer, validate citations, display.

## Setup
```
pip install -r requirements.txt
cp .env.example .env   # set OPENROUTER_API_KEY, never commit it
export PYTHONPATH=. 
uvicorn backend.main:app --port 8000 &
streamlit run app/streamlit_app.py
```
Env vars: `OPENROUTER_API_KEY`, `LLM_MODEL`, `EMBED_MODEL`, `RERANK_MODEL`, `CBAI_ROOT`, `API_URL`.

## API
`GET /api/v1/health` · `POST /api/v1/repositories/index` · `GET /api/v1/repositories` · `GET /api/v1/repositories/{id}` · `POST /api/v1/search` · `POST /api/v1/chat`. Interactive docs at `/docs`.

## Evaluation
30 hand-written questions (architecture, function, class, import, flow, docs, unanswerable) on fastapi/fastapi. Run `python -m src.evaluation.evaluate`. Metrics: Recall/Hit/MRR@K (hybrid vs reranked), citation validity, LLM-judged faithfulness/relevance (same-model judge, biased), latency. Measured results are written to `docs/eval_results.json`.

## Limitations
Python and Markdown only. Gold labels are file-level. Free LLMs are rate-limited and the judge is self-judging. Indexes are ephemeral on free hosting. Tests and example folders are excluded from indexing.

## Future work
More languages (tree-sitter), call-graph retrieval, incremental re-indexing, streaming answers.

## Screenshots
Add after running the app.

## Attribution
Evaluated on [FastAPI](https://github.com/fastapi/fastapi) (MIT, © Sebastián Ramírez). Repository content is used for indexing only; respect each repository's license.
