from pathlib import Path
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches
from docx.enum.table import WD_TABLE_ALIGNMENT
from pptx import Presentation
from pptx.util import Inches as PptInches, Pt


OUTPUT_DIR = Path(__file__).resolve().parent


def add_heading(doc, text, level=1):
    doc.add_heading(text, level=level)


def generate_docx():
    doc = Document()
    sec = doc.sections[0]
    sec.top_margin = Inches(0.75)
    sec.bottom_margin = Inches(0.75)

    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run("CAMPUSAI")
    run.bold = True
    run.font.size = Inches(0.34)
    title.add_run("\nMultilingual AI-Powered College Enquiry Chatbot").bold = True
    title.add_run("\nFinal Year Engineering Project")
    title.add_run("\nAcademic Project Report")

    add_heading(doc, "Abstract", 1)
    doc.add_paragraph(
        "CampusAI is a multilingual college enquiry system supporting English, Hindi, and Kannada "
        "through a React frontend, FastAPI backend, ChromaDB RAG, live web search, browser voice, "
        "and a standalone Tkinter desktop voice assistant. It supports guest and registered-user "
        "chat, structured source citations, conversation context, dynamic FAQ suggestions, and "
        "separate college-specific retrieval metadata."
    )

    sections = [
        ("Introduction", "CampusAI provides general and institution-specific education information for Indian students."),
        ("Problem Statement", "Students require current, multilingual, institution-specific, and source-backed college information."),
        ("Objectives", "To provide multilingual text and voice enquiry, RAG, online search, college identification, citations, and FAQ assistance."),
        ("Literature Survey", "The implementation uses retrieval-augmented generation, speech recognition, text-to-speech, vector databases, and provider-independent LLM adapters."),
        ("Existing System", "The baseline contained FastAPI services, React UI, ChromaDB, MySQL, authentication, RAG, Tavily search, and two voice clients."),
        ("Proposed System", "The proposed pipeline classifies questions, resolves institutions and context, retrieves relevant RAG evidence, searches current information when required, and generates grounded answers."),
        ("Software and Hardware Requirements", "Python 3.10+, Node.js 18+, Windows microphone support, optional MySQL 8.0, modern browser, and valid provider API keys."),
        ("System Architecture", "React/Vite -> FastAPI -> Language/Classifier -> RAG + Tavily -> AI provider; MySQL stores users and history; ChromaDB stores indexed evidence."),
        ("Database Design", "MySQL tables are users, conversations, and messages. Conversations belong to users and messages belong to conversations. Source citations and suggested FAQs are JSON fields."),
        ("Question Classification", "The classifier identifies general, college-specific, follow-up, comparison, and current-information categories."),
        ("College Identification", "The resolver recognizes full names and supported aliases/abbreviations and preserves institution context across follow-up questions."),
        ("Website Discovery", "The collector discovers configured or verified official domains, checks robots.txt, crawls only the same host, extracts HTML text, hashes content, and stores source metadata."),
        ("RAG Implementation", "PDF/DOCX and collected website text are chunked, embedded, stored in ChromaDB, and retrieved with college metadata filtering."),
        ("Online Search", "Tavily results are deduplicated and ranked; official academic/government domains receive higher trust than social or general web sources."),
        ("Multilingual Support", "English, Hindi, Kannada, Hinglish, and Kanglish detection are supported. Search query expansion and target-language generation are integrated."),
        ("FAQ Suggestions", "Four dynamic, question-specific FAQs are returned as clickable suggestions in English, Hindi, or Kannada."),
        ("Browser Voice Assistant", "The browser captures MediaRecorder audio, sends it to Whisper STT, forwards transcripts to chat, and uses backend or Web Speech TTS."),
        ("Desktop Voice Assistant", "Tkinter, openWakeWord, sounddevice, local wake-word detection, FastAPI STT/chat integration, and Windows speech synthesis remain separate from the web app."),
        ("Testing and Results", "Automated backend, desktop, RAG, security, language, search, classification, and frontend build tests were executed. A test summary is maintained in Documentation/TEST_RESULTS.md."),
        ("Advantages", "Source-grounded responses, guest mode, multilingual support, separate voice components, provider failover, and saved authenticated chat history."),
        ("Limitations", "Live search, live AI providers, MySQL, browser microphone, and desktop wake-word functionality depend on external services and hardware."),
        ("Future Enhancements", "Add a configurable institution registry, broader crawlers, source freshness scheduling, stronger multi-college embeddings, and automated browser/device testing."),
        ("Conclusion", "CampusAI demonstrates a practical multilingual, voice-enabled college enquiry architecture based on RAG and live search."),
    ]
    for heading, body in sections:
        add_heading(doc, heading, 1)
        doc.add_paragraph(body)

    add_heading(doc, "References", 1)
    references = [
        "FastAPI documentation",
        "SQLAlchemy documentation",
        "ChromaDB documentation",
        "Tavily Search API documentation",
        "Groq, OpenAI, and Google Gemini API documentation",
        "React, TypeScript, Vite, and Web Speech API documentation",
    ]
    for ref in references:
        doc.add_paragraph(ref, style="List Bullet")

    path = OUTPUT_DIR / "CampusAI_Project_Report.docx"
    doc.save(path)
    return path


def generate_pptx():
    prs = Presentation()
    prs.slide_width = PptInches(13.333)
    prs.slide_height = PptInches(7.5)

    slides = [
        ("CampusAI", "Multilingual AI-Powered College Enquiry Chatbot"),
        ("Problem", "Students need current, reliable, multilingual college information."),
        ("System Architecture", "React UI -> FastAPI -> Classification -> RAG/ChromaDB + Tavily -> AI Provider"),
        ("Core Modules", "Language detection | Institution resolver | RAG | Web search | FAQ generation | Voice"),
        ("Question Pipeline", "Detect language -> classify -> identify college -> retrieve evidence -> generate grounded answer"),
        ("Voice Interfaces", "Browser MediaRecorder/Whisper/Web Speech | Desktop Wake Word/Tkinter/Windows SAPI"),
        ("Storage", "MySQL: users, conversations, messages | ChromaDB: PDF/DOCX and collected website chunks"),
        ("Testing", "Backend, desktop, RAG, security, multilingual, search, and frontend build verification"),
        ("Limitations", "External API keys, MySQL availability, microphone hardware, website access, and robots.txt"),
        ("Conclusion", "CampusAI provides an extensible source-grounded multilingual college enquiry platform"),
    ]

    for title, body in slides:
        slide = prs.slides.add_slide(prs.slide_layouts[1])
        slide.shapes.title.text = title
        slide.placeholders[1].text = body
        for paragraph in slide.placeholders[1].text_frame.paragraphs:
            paragraph.font.size = Pt(22)

    path = OUTPUT_DIR / "CampusAI_Project_Presentation.pptx"
    prs.save(path)
    return path


if __name__ == "__main__":
    print(generate_docx())
    print(generate_pptx())
