from functools import lru_cache
from src import config as C
@lru_cache(1)
def _m():
    from sentence_transformers import CrossEncoder
    return CrossEncoder(C.RERANK_MODEL, max_length=384)
def rerank(q, chunks, k=C.TOP_K_RERANK):
    try:
        sc = _m().predict([(q, f"{c['symbol_name']}\n{c['code'][:1500]}") for c in chunks], batch_size=16)
        for c, s in zip(chunks, sc): c["rerank_score"] = float(s)
        return sorted(chunks, key=lambda c: -c["rerank_score"])[:k]
    except Exception:
        return chunks[:k]   # graceful fallback
