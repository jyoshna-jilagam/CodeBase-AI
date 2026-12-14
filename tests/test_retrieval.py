import numpy as np, faiss
from src.retrieval.hybrid_search import rrf
from src.retrieval.keyword_search import BM25
from src.retrieval import vector_store as V
from src.generation.answer_generator import validate
def mk(n, code): return dict(symbol_name=n, parent="module", file_path=f"{n}.py", imports="", docstring="", code=code)
def test_rrf(): assert rrf([[(1, 0), (2, 0)], [(2, 0), (3, 0)]])[0][0] == 2
def test_bm25():
    b = BM25([mk("get_openapi", "def get_openapi(): pass"), mk("alpha", "x"), mk("beta", "y"), mk("gamma", "z")])
    assert b.search("get_openapi", 1)[0][0] == 0
def test_faiss():
    v = np.eye(4, dtype="float32"); idx = faiss.IndexFlatIP(4); idx.add(v)
    assert V.search(idx, v[2:3], 2)[0][0] == 2
    assert V.search(faiss.IndexFlatIP(4), v[:1], 3) == []
def test_embed_shape():
    from src.embeddings.embedder import embed
    e = embed(["hello", "world"]); assert e.shape[0] == 2 and abs(np.linalg.norm(e[0]) - 1) < 1e-3
def test_citations():
    ch = [dict(file_path="a.py", start_line=1, end_line=10)]
    assert validate("[a.py:2-5] [b.py:1-2] [a.py:5-50]", ch) == (["a.py:2-5"], ["b.py:1-2", "a.py:5-50"])
