import hashlib
import re
from pathlib import Path
from typing import List, Tuple
from pydantic import BaseModel


class DocumentChunk(BaseModel):
    chunk_id: str
    source_name: str
    file_hash: str
    text: str
    page_number: int | None = None
    chunk_index: int


class DocumentProcessor:
    """Extracts, cleans, and chunks PDF and DOCX college documents."""

    SUPPORTED_EXTENSIONS = {".pdf", ".docx"}

    def __init__(self, chunk_size: int = 800, chunk_overlap: int = 150) -> None:
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def list_supported_files(self, documents_dir: Path) -> List[Path]:
        if not documents_dir.exists():
            return []
        return sorted(
            p
            for p in documents_dir.iterdir()
            if p.is_file() and p.suffix.lower() in self.SUPPORTED_EXTENSIONS
        )

    @staticmethod
    def compute_file_hash(file_path: Path) -> str:
        digest = hashlib.sha256()
        with file_path.open("rb") as f:
            for block in iter(lambda: f.read(65536), b""):
                digest.update(block)
        return digest.hexdigest()

    @staticmethod
    def clean_text(raw: str) -> str:
        text = raw.replace("\x00", " ")
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    def extract_pdf_pages(self, file_path: Path) -> List[Tuple[int | None, str]]:
        from pypdf import PdfReader

        reader = PdfReader(str(file_path))
        pages: List[Tuple[int | None, str]] = []
        for idx, page in enumerate(reader.pages, start=1):
            extracted = self.clean_text(page.extract_text() or "")
            if extracted:
                pages.append((idx, extracted))
        return pages

    def extract_docx_sections(self, file_path: Path) -> List[Tuple[int | None, str]]:
        from docx import Document

        doc = Document(str(file_path))
        parts: List[str] = []

        for para in doc.paragraphs:
            text = para.text.strip()
            if text:
                parts.append(text)

        for table in doc.tables:
            for row in table.rows:
                cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if cells:
                    parts.append(" | ".join(cells))

        cleaned = self.clean_text("\n".join(parts))
        return [(None, cleaned)] if cleaned else []

    def split_text(self, text: str) -> List[str]:
        if len(text) <= self.chunk_size:
            return [text] if text else []

        chunks: List[str] = []
        start = 0
        length = len(text)

        while start < length:
            end = min(start + self.chunk_size, length)
            if end < length:
                # Prefer breaking at paragraph, sentence, or whitespace boundary
                break_at = max(
                    text.rfind("\n\n", start, end),
                    text.rfind(". ", start, end),
                    text.rfind(" ", start, end),
                )
                if break_at > start + self.chunk_size // 2:
                    end = break_at + (1 if text[break_at] != "\n" else 0)

            piece = text[start:end].strip()
            if piece:
                chunks.append(piece)

            if end >= length:
                break
            start = max(start + 1, end - self.chunk_overlap)

        return chunks

    def process_file(self, file_path: Path) -> List[DocumentChunk]:
        suffix = file_path.suffix.lower()
        if suffix == ".pdf":
            sections = self.extract_pdf_pages(file_path)
        elif suffix == ".docx":
            sections = self.extract_docx_sections(file_path)
        else:
            return []

        file_hash = self.compute_file_hash(file_path)
        chunks: List[DocumentChunk] = []
        chunk_idx = 0

        for page_num, section_text in sections:
            for piece in self.split_text(section_text):
                chunks.append(
                    DocumentChunk(
                        chunk_id=f"{file_path.name}::{file_hash[:10]}::{chunk_idx}",
                        source_name=file_path.name,
                        file_hash=file_hash,
                        text=piece,
                        page_number=page_num,
                        chunk_index=chunk_idx,
                    )
                )
                chunk_idx += 1

        return chunks
