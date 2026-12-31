import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = Path(os.getenv("DOC_DB_PATH", str(ROOT / "data" / "workspace.sqlite3")))
MAX_PDF_BYTES = 15 * 1024 * 1024
MAX_PAGES = 120
MAX_DOCS = 8
MAX_CHARS = 400_000
MAX_CHUNKS = 2500
TTL_SECONDS = 24 * 60 * 60
EMBED_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
QA_MODEL = "deepset/minilm-uncased-squad2"
RETRIEVAL_MODE = os.getenv("DOC_RETRIEVAL", "lite").lower()
QA_MODE = os.getenv("DOC_QA", "extractive").lower()
