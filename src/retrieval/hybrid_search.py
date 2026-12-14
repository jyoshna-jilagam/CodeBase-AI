import json
from src import config as C
from src.embeddings.embedder import embed
from src.retrieval import vector_store as V
from src.retrieval.keyword_search import BM25
_cache = {}
PFX = "Represent this sentence for searching relevant passages: "
def load_repo(rid):
    if rid not in _cache:
        ch = [json.loads(l) for l in (C.META_DIR / f"{rid}_chunks.jsonl").read_text().splitlines() if l]
        _cache[rid] = (ch, V.load(rid), BM25(ch))
    return _cache[rid]
def rrf(lists, k=C.RRF_K):
    sc = {}
    for l in lists:
        for r, (i, _) in enumerate(l): sc[i] = sc.get(i, 0) + 1 / (k + r + 1)
    return sorted(sc.items(), key=lambda x: -x[1])
def hybrid(rid, q, k=C.TOP_K_RETRIEVE, language=None):
    ch, idx, bm = load_repo(rid)
    ok = lambda x: language is None or ch[x[0]]["language"] == language
    sem = [x for x in V.search(idx, embed([PFX + q]), k * 3) if ok(x)][:k]
    kw = [x for x in bm.search(q, k * 3) if ok(x)][:k]
    return [dict(ch[i], rrf=round(s, 5)) for i, s in rrf([sem, kw])[:k]]
