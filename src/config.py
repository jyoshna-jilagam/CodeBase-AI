import os
from pathlib import Path
ROOT = Path(os.getenv("CBAI_ROOT", str(Path(__file__).resolve().parents[1])))
REPO_DIR, INDEX_DIR, META_DIR = ROOT/"data/repositories", ROOT/"data/indexes", ROOT/"data/metadata"
EMBED_MODEL = os.getenv("EMBED_MODEL", "BAAI/bge-small-en-v1.5")
RERANK_MODEL = os.getenv("RERANK_MODEL", "cross-encoder/ms-marco-MiniLM-L-6-v2")
LLM_MODEL = os.getenv("LLM_MODEL", "meta-llama/llama-3.1-8b-instruct:free")
MAX_FILE_BYTES = 300_000
MAX_CHUNK_LINES = 120
SUPPORTED_EXT = {".py": "python", ".md": "markdown"}
EXCLUDE_DIRS = {".git","node_modules","venv",".venv","__pycache__","build","dist",".github","site-packages","tests","docs_src"}
TOP_K_RETRIEVE, TOP_K_RERANK, RRF_K = 30, 6, 60
