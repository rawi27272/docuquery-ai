"""Parse text PDFs, preserve page numbers, and chunk overlapping text."""
from io import BytesIO
import re
from dataclasses import dataclass
from .config import MAX_PDF_BYTES, MAX_PAGES, MAX_CHARS, MAX_CHUNKS
from .errors import DocumentError

try:
    from PyPDF2 import PdfReader
except ImportError:  # Maintained successor; works in test environments.
    from pypdf import PdfReader

@dataclass(frozen=True)
class Page:
    number: int
    text: str

@dataclass(frozen=True)
class Chunk:
    page: int
    number: int
    text: str

def normalize_text(value: str) -> str:
    value = value.replace("\x00", " ").replace("\u00ad", "")
    value = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", value)
    return re.sub(r"\s+", " ", value).strip()

def parse_pdf(content: bytes) -> tuple[list[Page], int]:
    if len(content) > MAX_PDF_BYTES:
        raise DocumentError("PDF exceeds the 15 MB file limit.", 413)
    if not content.lstrip().startswith(b"%PDF-"):
        raise DocumentError("The uploaded file is not a valid PDF.")
    try:
        reader = PdfReader(BytesIO(content), strict=False)
        if reader.is_encrypted:
            raise DocumentError("Password-protected PDFs are not supported. Upload an unlocked copy.")
        total = len(reader.pages)
        if total > MAX_PAGES:
            raise DocumentError(f"PDF exceeds the {MAX_PAGES}-page limit.", 413)
        pages = []
        chars = 0
        for idx, page in enumerate(reader.pages, 1):
            txt = normalize_text(page.extract_text() or "")
            chars += len(txt)
            if chars > MAX_CHARS:
                raise DocumentError("Extracted text exceeds the document size limit.", 413)
            if txt:
                pages.append(Page(idx, txt))
    except DocumentError:
        raise
    except Exception as exc:
        raise DocumentError("PDF could not be parsed. It may be corrupted or unsupported.") from exc
    if not pages:
        raise DocumentError("No selectable text found. Scanned/image-only PDFs need OCR first.")
    return pages, total

def make_chunks(pages: list[Page], size: int = 160, overlap: int = 30) -> list[Chunk]:
    if size < 1 or not 0 <= overlap < size:
        raise ValueError("Chunk size must exceed overlap.")
    result = []
    for page in pages:
        words = page.text.split()
        start = 0
        while start < len(words):
            result.append(Chunk(page.number, len(result) + 1, " ".join(words[start:start+size])))
            if len(result) > MAX_CHUNKS:
                raise DocumentError("Document contains too many text chunks.", 413)
            if start + size >= len(words):
                break
            start += size - overlap
    return result
