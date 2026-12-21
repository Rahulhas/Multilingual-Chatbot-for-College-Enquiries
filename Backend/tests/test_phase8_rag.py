from pathlib import Path
from docx import Document
from fpdf import FPDF
import pytest
from config import Settings
from document_processor import DocumentProcessor
from rag import RAGService


def _create_sample_pdf(path: Path, body: str) -> None:
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=12)
    pdf.multi_cell(0, 8, body)
    pdf.output(str(path))


def _create_sample_docx(path: Path, heading: str, body: str) -> None:
    doc = Document()
    doc.add_heading(heading, level=1)
    doc.add_paragraph(body)
    table = doc.add_table(rows=2, cols=2)
    table.rows[0].cells[0].text = "Program"
    table.rows[0].cells[1].text = "Annual Tuition"
    table.rows[1].cells[0].text = "B.Tech CSE"
    table.rows[1].cells[1].text = "INR 1,25,000"
    doc.save(str(path))


def test_document_processor_extracts_and_chunks_pdf_and_docx(tmp_path: Path):
    pdf_path = tmp_path / "admissions.pdf"
    docx_path = tmp_path / "fees.docx"

    _create_sample_pdf(
        pdf_path,
        "Undergraduate engineering admissions require 45 percent aggregate in Physics, Chemistry, and Mathematics. " * 15,
    )
    _create_sample_docx(
        docx_path,
        "Fee Structure",
        "Merit scholarships provide up to 50 percent tuition fee waiver for eligible students.",
    )

    processor = DocumentProcessor(chunk_size=300, chunk_overlap=50)
    pdf_chunks = processor.process_file(pdf_path)
    docx_chunks = processor.process_file(docx_path)

    assert len(pdf_chunks) >= 2
    assert pdf_chunks[0].page_number == 1
    assert len(docx_chunks) == 1
    assert "B.Tech CSE | INR 1,25,000" in docx_chunks[0].text


@pytest.mark.anyio
async def test_rag_service_ingests_and_retrieves_from_chromadb(tmp_path: Path):
    docs_dir = tmp_path / "documents"
    chroma_dir = tmp_path / "chroma_db"
    docs_dir.mkdir()

    _create_sample_pdf(
        docs_dir / "hostel_rules.pdf",
        "Hostel accommodation includes single and twin-sharing rooms with Wi-Fi, 24/7 security, and mess dining.",
    )
    _create_sample_docx(
        docs_dir / "scholarships.docx",
        "Scholarships",
        "National Scholarship Portal (NSP) and state post-matric scholarships are open until December 15.",
    )

    settings = Settings(
        documents_dir=str(docs_dir),
        chroma_persist_dir=str(chroma_dir),
        gemini_api_key="",
        openai_api_key="",
    )
    rag = RAGService(settings)

    stats = rag.ingest_documents()
    assert stats["files_indexed"] == 2
    assert stats["total_chunks"] >= 2

    # Second run skips unchanged documents
    stats_again = rag.ingest_documents()
    assert stats_again["files_indexed"] == 0

    results = await rag.retrieve("hostel mess rooms and security", top_k=2)
    assert len(results) >= 1
    assert results[0].category == "college_doc"
    assert results[0].verified is True


@pytest.mark.anyio
async def test_collected_website_chunks_are_isolated_by_college(tmp_path: Path):
    settings = Settings(
        documents_dir=str(tmp_path / "documents"),
        chroma_persist_dir=str(tmp_path / "chroma_db"),
        gemini_api_key="",
        openai_api_key="",
    )
    rag = RAGService(settings)
    stats = rag.ingest_collected_documents(
        [
            {
                "college": "IIT Bombay",
                "college_id": "iit-bombay",
                "source_url": "https://www.iitb.ac.in/hostel",
                "title": "IIT Bombay Hostel",
                "text": "IIT Bombay hostel rooms include Wi-Fi, mess dining, and twin sharing accommodation.",
                "collected_at": "2026-12-17T00:00:00Z",
                "content_hash": "iitbombay123",
            },
            {
                "college": "Delhi University",
                "college_id": "delhi-university",
                "source_url": "https://www.du.ac.in/hostel",
                "title": "Delhi University Hostel",
                "text": "Delhi University hostel fees and accommodation differ between constituent colleges.",
                "collected_at": "2026-12-17T00:00:00Z",
                "content_hash": "delhiuni123",
            },
        ]
    )
    assert stats["chunks_added"] == 2

    iit_results = await rag.retrieve(
        "hostel accommodation mess",
        top_k=4,
        college_id="iit-bombay",
    )
    assert iit_results
    assert all("IIT Bombay" in result.title or "iitb.ac.in" in (result.url or "") for result in iit_results)
