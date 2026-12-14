from functools import lru_cache
from src import config as C
@lru_cache(1)
def model():
    from sentence_transformers import SentenceTransformer
    m = SentenceTransformer(C.EMBED_MODEL); m.max_seq_length = 256; return m
def chunk_text(c):
    return f"{c['file_path']} {c['symbol_type']} {c['symbol_name']}\n{c['docstring']}\n{c['code']}"[:1500]
def embed(texts, bs=64):
    return model().encode(list(texts), batch_size=bs, normalize_embeddings=True, show_progress_bar=False).astype("float32")
