import numpy as np, faiss
from src import config as C
from src.embeddings.embedder import embed, chunk_text
def build(rid, chunks):
    """Embed only chunks not in cache (chunk_id includes code hash); persist cache + FAISS index."""
    C.INDEX_DIR.mkdir(parents=True, exist_ok=True)
    cp = C.INDEX_DIR / f"{rid}.npz"; cache = {}
    if cp.exists():
        z = np.load(cp); cache = dict(zip(z["ids"].tolist(), z["vecs"]))
    new = [c for c in chunks if c["chunk_id"] not in cache]
    if new:
        for c, v in zip(new, embed([chunk_text(c) for c in new])): cache[c["chunk_id"]] = v
    vecs = np.stack([cache[c["chunk_id"]] for c in chunks]).astype("float32")
    np.savez(cp, ids=np.array([c["chunk_id"] for c in chunks]), vecs=vecs)
    idx = faiss.IndexFlatIP(vecs.shape[1]); idx.add(vecs)   # normalized vectors: inner product = cosine
    faiss.write_index(idx, str(C.INDEX_DIR / f"{rid}.faiss"))
    return len(new)
def load(rid): return faiss.read_index(str(C.INDEX_DIR / f"{rid}.faiss"))
def search(idx, qvec, k):
    if idx.ntotal == 0: return []
    s, i = idx.search(qvec, min(k, idx.ntotal))
    return [(int(a), float(b)) for a, b in zip(i[0], s[0]) if a >= 0]
