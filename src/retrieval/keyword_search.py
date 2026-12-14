import re
from rank_bm25 import BM25Okapi
def tok(s):
    s = re.sub(r"([a-z])([A-Z])", r"\1 \2", s)
    return [w for w in re.findall(r"[A-Za-z0-9]+", s.lower()) if len(w) > 1]
def doc(c):
    return f"{c['symbol_name']} {c['symbol_name']} {c['parent']} {c['file_path']} {c['imports']} {c['docstring']} {c['code']}"
class BM25:
    def __init__(self, chunks): self.b = BM25Okapi([tok(doc(c)) for c in chunks])
    def search(self, q, k):
        sc = self.b.get_scores(tok(q))
        top = sorted(range(len(sc)), key=lambda i: -sc[i])[:k]
        return [(i, float(sc[i])) for i in top if sc[i] > 0]
