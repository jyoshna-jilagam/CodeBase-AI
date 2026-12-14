import json, time
from collections import Counter
from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from src import config as C
from src.security.validation import validate_github_url
from src.ingestion.github_loader import ingest_repo
from src.chunking.code_chunker import chunk_repo
from src.retrieval import vector_store as V
from src.retrieval.hybrid_search import hybrid, _cache
from src.reranking.reranker import rerank
from src.generation.answer_generator import answer
app = FastAPI(title="CodeBase AI")
STATUS = {}
class IndexReq(BaseModel): url: str = Field(max_length=200); force: bool = False
class SearchReq(BaseModel):
    repository_id: str; query: str = Field(min_length=2, max_length=500)
    top_k: int = Field(6, ge=1, le=20); language: str | None = None; rerank: bool = True
class ChatReq(BaseModel):
    repository_id: str; question: str = Field(min_length=2, max_length=800); top_k: int = Field(6, ge=1, le=12)
class Chunk(BaseModel):
    chunk_id: str = ""; file_path: str; language: str; symbol_name: str; symbol_type: str
    start_line: int; end_line: int; code: str; commit_sha: str = ""
    rrf: float | None = None; rerank_score: float | None = None
class SearchResp(BaseModel): results: list[Chunk]; latency_ms: float
class ChatResp(BaseModel):
    answer: str; mode: str; citations_valid: list[str]; citations_invalid: list[str]; evidence: list[Chunk]; latency_ms: float

def _meta(rid):
    p = C.META_DIR / f"{rid}.json"
    if "/" in rid or ".." in rid or not p.exists(): raise HTTPException(404, "repository not found")
    m = json.loads(p.read_text()); m.pop("files", None)
    m["status"] = STATUS.get(rid) or ("ready" if (C.INDEX_DIR / f"{rid}.faiss").exists() else "not_indexed")
    return m
def _job(url, force):
    o, n = validate_github_url(url); rid = f"{o}__{n}"
    try:
        meta = ingest_repo(url, force); STATUS[rid] = "indexing"
        V.build(rid, chunk_repo(meta)); _cache.pop(rid, None); STATUS[rid] = "ready"
    except Exception as e: STATUS[rid] = f"failed: {str(e)[:150]}"

@app.get("/api/v1/health")
def health(): return {"status": "ok"}
@app.post("/api/v1/repositories/index", status_code=202)
def index(req: IndexReq, bg: BackgroundTasks):
    try: o, n = validate_github_url(req.url)
    except ValueError as e: raise HTTPException(422, str(e))
    rid = f"{o}__{n}"
    if STATUS.get(rid) in ("cloning", "indexing"): raise HTTPException(409, "indexing already running")
    STATUS[rid] = "cloning"; bg.add_task(_job, req.url, req.force)
    return {"repository_id": rid, "status": "cloning"}
@app.get("/api/v1/repositories")
def repos():
    return [_meta(p.stem) for p in sorted(C.META_DIR.glob("*.json")) if not p.stem.endswith("_chunks")] if C.META_DIR.exists() else []
@app.get("/api/v1/repositories/{rid}")
def repo(rid: str):
    m = _meta(rid); p = C.META_DIR / f"{rid}_chunks.jsonl"
    m["chunk_stats"] = dict(Counter(json.loads(l)["symbol_type"] for l in p.read_text().splitlines() if l)) if p.exists() else {}
    return m
def _retrieve(rid, q, k, lang=None, rr=True):
    _meta(rid)
    if STATUS.get(rid) != "ready" and not (C.INDEX_DIR / f"{rid}.faiss").exists(): raise HTTPException(409, "repository not indexed yet")
    cand = hybrid(rid, q, language=lang)
    return rerank(q, cand, k) if rr else cand[:k]
@app.post("/api/v1/search", response_model=SearchResp)
def search(r: SearchReq):
    t = time.time(); res = _retrieve(r.repository_id, r.query, r.top_k, r.language, r.rerank)
    return {"results": res, "latency_ms": (time.time() - t) * 1000}
@app.post("/api/v1/chat", response_model=ChatResp)
def chat(r: ChatReq):
    t = time.time(); ev = _retrieve(r.repository_id, r.question, r.top_k); a = answer(r.question, ev)
    return {"answer": a["answer"], "mode": a["mode"], "citations_valid": a["valid"], "citations_invalid": a["invalid"],
            "evidence": ev, "latency_ms": (time.time() - t) * 1000}
