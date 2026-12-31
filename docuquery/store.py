"""SQLite metadata and page-aware text; all operations scoped by workspace capability."""
import sqlite3
import secrets
import time
import hashlib
from contextlib import contextmanager
from pathlib import Path
from .config import DB_PATH, MAX_DOCS, MAX_CHUNKS, TTL_SECONDS
from .errors import DocumentError
from .parsing import parse_pdf, make_chunks

class Store:
    def __init__(self, path=DB_PATH):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as conn:
            conn.executescript("""
                PRAGMA journal_mode=WAL;
                CREATE TABLE IF NOT EXISTS workspaces(
                    id TEXT PRIMARY KEY, touched REAL NOT NULL);
                CREATE TABLE IF NOT EXISTS documents(
                    id TEXT PRIMARY KEY, workspace TEXT NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
                    name TEXT NOT NULL, sha TEXT NOT NULL, pages INTEGER NOT NULL,
                    text_pages INTEGER NOT NULL, chunks INTEGER NOT NULL, size INTEGER NOT NULL,
                    created REAL NOT NULL, UNIQUE(workspace, sha));
                CREATE TABLE IF NOT EXISTS chunks(
                    doc_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
                    page INTEGER NOT NULL, number INTEGER NOT NULL, text TEXT NOT NULL,
                    PRIMARY KEY(doc_id, number));
                CREATE INDEX IF NOT EXISTS documents_workspace ON documents(workspace);
            """)

    @contextmanager
    def connect(self):
        conn = sqlite3.connect(self.path, timeout=20)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    @staticmethod
    def _purge(conn):
        conn.execute("DELETE FROM workspaces WHERE touched < ?", (time.time() - TTL_SECONDS,))

    @classmethod
    def _verify(cls, conn, workspace):
        cls._purge(conn)
        found = conn.execute("SELECT id FROM workspaces WHERE id=?", (workspace,)).fetchone()
        if not found:
            raise DocumentError("Workspace expired or invalid. Start a new workspace.", 404)
        conn.execute("UPDATE workspaces SET touched=? WHERE id=?", (time.time(), workspace))

    def create_workspace(self):
        token = secrets.token_urlsafe(32)
        with self.connect() as conn:
            self._purge(conn)
            conn.execute("INSERT INTO workspaces VALUES(?,?)", (token, time.time()))
        return token

    def delete_workspace(self, workspace):
        with self.connect() as conn:
            self._verify(conn, workspace)
            conn.execute("DELETE FROM workspaces WHERE id=?", (workspace,))

    def list_documents(self, workspace):
        with self.connect() as conn:
            self._verify(conn, workspace)
            return [dict(r) for r in conn.execute(
                "SELECT id,name,pages,text_pages,chunks,size,created FROM documents WHERE workspace=? ORDER BY created DESC",
                (workspace,))]

    def upload(self, workspace, name, content):
        import re
        name = str(name).replace("\\", "/").split("/")[-1]
        name = re.sub(r"[\x00-\x1f\x7f]", "", name)[:180] or "document.pdf"
        digest = hashlib.sha256(content).hexdigest()
        with self.connect() as conn:
            self._verify(conn, workspace)
            existing = conn.execute("SELECT id FROM documents WHERE workspace=? AND sha=?", (workspace,digest)).fetchone()
            if existing:
                raise DocumentError("This PDF is already indexed in your workspace.", 409)
            total = conn.execute("SELECT count(*) FROM documents WHERE workspace=?", (workspace,)).fetchone()[0]
            if total >= MAX_DOCS:
                raise DocumentError(f"Maximum {MAX_DOCS} documents per workspace.", 413)
        pages, total_pages = parse_pdf(content)
        chunks = make_chunks(pages)
        doc_id = secrets.token_hex(16)
        with self.connect() as conn:
            self._verify(conn, workspace)
            if conn.execute("SELECT 1 FROM documents WHERE workspace=? AND sha=?", (workspace,digest)).fetchone():
                raise DocumentError("This PDF is already indexed in your workspace.", 409)
            count, chunk_total = conn.execute("SELECT count(*),coalesce(sum(chunks),0) FROM documents WHERE workspace=?", (workspace,)).fetchone()
            if count >= MAX_DOCS or chunk_total + len(chunks) > MAX_CHUNKS:
                raise DocumentError("Workspace document or chunk limit reached.", 413)
            conn.execute("INSERT INTO documents VALUES(?,?,?,?,?,?,?,?,?)",
                         (doc_id, workspace, name, digest, total_pages, len(pages), len(chunks), len(content), time.time()))
            conn.executemany("INSERT INTO chunks VALUES(?,?,?,?)",
                             [(doc_id, c.page, c.number, c.text) for c in chunks])
        return next(r for r in self.list_documents(workspace) if r["id"] == doc_id)

    def delete_document(self, workspace, doc_id):
        with self.connect() as conn:
            self._verify(conn, workspace)
            deleted = conn.execute("DELETE FROM documents WHERE workspace=? AND id=?", (workspace,doc_id))
            if deleted.rowcount == 0:
                raise DocumentError("Document not found in your workspace.", 404)

    def chunks(self, workspace, document_ids=None):
        with self.connect() as conn:
            self._verify(conn, workspace)
            result = [dict(r) for r in conn.execute(
                """SELECT d.id AS doc_id,d.name,c.page,c.number,c.text FROM documents d
                   JOIN chunks c ON d.id=c.doc_id WHERE d.workspace=? ORDER BY d.created,c.number""",
                (workspace,))]
        if document_ids is not None:
            allowed = set(document_ids)
            result = [r for r in result if r["doc_id"] in allowed]
        return result
