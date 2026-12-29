import asyncio
import logging
import re
import uuid
from typing import Dict, List
from sqlalchemy import select
from sqlalchemy.orm import Session
from ai_service import AIProviderError, generate_with_failover
from config import Settings
from database import Conversation, Message, User, utc_now
from language import LanguageService
from college_collector import CollegeWebsiteCollector, slugify_college
from question_classifier import classify_question, extract_institution
from rag import RAGService
from schemas import ChatRequest, ChatResponse, SourceCitation
from web_search import get_search_provider

logger = logging.getLogger(__name__)

PROGRAM_PATTERNS = {
    "mca": re.compile(r"\bmca\b|\bmasters?\s+of\s+computer\s+applications?\b", re.IGNORECASE),
    "mba": re.compile(r"\bmba\b|\bmasters?\s+of\s+business\s+administration\b", re.IGNORECASE),
    "bca": re.compile(r"\bbca\b|\bbachelors?\s+of\s+computer\s+applications?\b", re.IGNORECASE),
    "btech": re.compile(
        r"\bb\.?\s*tech\b|\bbachelors?\s+of\s+technology\b",
        re.IGNORECASE,
    ),
}


def should_search_web(category: str, rag_sources: List[SourceCitation]) -> bool:
    """Search when the category needs current/public information or RAG is insufficient."""
    if category in ("general", "college_specific", "comparison", "current"):
        return True
    return len(rag_sources) < 2


def build_suggested_faqs(
    question: str,
    category: str,
    institution: str | None,
    language: str,
) -> List[str]:
    lower = question.lower()
    program = "MCA" if "mca" in lower or "मास्टर" in question else None
    if "mba" in lower:
        program = "MBA"
    elif "bca" in lower:
        program = "BCA"
    elif "b.tech" in lower or "btech" in lower:
        program = "B.Tech"

    texts = {
        "en": {
            "fees": [f"What is the eligibility for {program} admission?", "Which entrance exam is required?", "Are scholarships available?", "Which documents are required?"],
            "hostel": ["What are the hostel fees?", "What facilities are included?", "How is hostel allotment done?", "Is a mess available?"],
            "scholarship": ["Who is eligible for scholarships?", "What documents are required?", "What is the application deadline?", "Are private college scholarships available?"],
            "default": ["What is the admission process?", "What documents are required?", "Which entrance exams are accepted?", "Are scholarships available?"],
        },
        "hi": {
            "fees": ["MCA प्रवेश की योग्यता क्या है?", "कौन सी प्रवेश परीक्षा आवश्यक है?", "क्या छात्रवृत्ति उपलब्ध है?", "कौन से दस्तावेज़ चाहिए?"],
            "hostel": ["छात्रावास का शुल्क कितना है?", "क्या सुविधाएं उपलब्ध हैं?", "छात्रावास आवंटन कैसे होता है?", "क्या मेस उपलब्ध है?"],
            "scholarship": ["छात्रवृत्ति के लिए कौन पात्र है?", "कौन से दस्तावेज़ चाहिए?", "आवेदन की अंतिम तिथि क्या है?", "क्या निजी कॉलेजों की छात्रवृत्ति मिलती है?"],
            "default": ["प्रवेश प्रक्रिया क्या है?", "कौन से दस्तावेज़ चाहिए?", "कौन सी प्रवेश परीक्षा मान्य है?", "क्या छात्रवृत्ति उपलब्ध है?"],
        },
        "kn": {
            "fees": ["MCA ಪ್ರವೇಶಕ್ಕೆ ಅರ್ಹತೆ ಏನು?", "ಯಾವ ಪ್ರವೇಶ ಪರೀಕ್ಷೆ ಬೇಕು?", "ವಿದ್ಯಾರ್ಥಿವೇತನ ಲಭ್ಯವಿದೆಯೇ?", "ಯಾವ ದಾಖಲೆಗಳು ಬೇಕು?"],
            "hostel": ["ಹಾಸ್ಟೆಲ್ ಶುಲ್ಕ ಎಷ್ಟು?", "ಯಾವ ಸೌಲಭ್ಯಗಳು ಲಭ್ಯ?", "ಹಾಸ್ಟೆಲ್ ಹಂಚಿಕೆ ಹೇಗೆ?", "ಮೆಸ್ ಲಭ್ಯವಿದೆಯೇ?"],
            "scholarship": ["ವಿದ್ಯಾರ್ಥಿವೇತನಕ್ಕೆ ಯಾರು ಅರ್ಹ?", "ಯಾವ ದಾಖಲೆಗಳು ಬೇಕು?", "ಅರ್ಜಿ ದಿನಾಂಕ ಯಾವುದು?", "ಖಾಸಗಿ ಕಾಲೇಜು ವಿದ್ಯಾರ್ಥಿವೇತನಗಳಿವೆಯೇ?"],
            "default": ["ಪ್ರವೇಶ ಪ್ರಕ್ರಿಯೆ ಏನು?", "ಯಾವ ದಾಖಲೆಗಳು ಬೇಕು?", "ಯಾವ ಪ್ರವೇಶ ಪರೀಕ್ಷೆ ಸ್ವೀಕಾರ?", "ವಿದ್ಯಾರ್ಥಿವೇತನ ಲಭ್ಯವಿದೆಯೇ?"],
        },
    }
    lang = language if language in texts else "en"
    if "hostel" in lower or "छात्रावास" in question or "ಹಾಸ್ಟೆಲ್" in question:
        selected = texts[lang]["hostel"]
    elif "scholarship" in lower or "छात्रवृत्ति" in question or "ವಿದ್ಯಾರ್ಥಿವೇತನ" in question:
        selected = texts[lang]["scholarship"]
    elif "fee" in lower or "fees" in lower or "शुल्क" in question or "ಶುಲ್ಕ" in question:
        selected = texts[lang]["fees"]
    else:
        selected = texts[lang]["default"]

    if institution:
        institution_label = institution
        if lang == "en":
            selected = [f"{item} at {institution_label}?" if not item.endswith("?") else f"{item[:-1]} at {institution_label}?" for item in selected]
    return selected[:4]


def filter_relevant_sources(
    question: str, sources: List[SourceCitation]
) -> List[SourceCitation]:
    """Keep evidence specific to an explicitly named degree program."""
    requested_programs = [
        pattern for pattern in PROGRAM_PATTERNS.values() if pattern.search(question)
    ]
    if not requested_programs:
        return sources

    return [
        source
        for source in sources
        if any(
            pattern.search(
                " ".join((source.title, source.snippet or "", source.url or ""))
            )
            for pattern in requested_programs
        )
    ]


class ChatbotService:
    """
    Central orchestrator for every user question:
    1. Language resolution (English, Hindi, Kannada)
    2. Parallel ChromaDB RAG retrieval + automatic internet search
    3. Provider-independent LLM generation with automatic failover
    4. Optional MySQL persistence for registered users (guests stay temporary)
    """

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.language_service = LanguageService()
        self.rag_service = RAGService(settings)
        self.search_provider = get_search_provider(settings)
        self.college_collector = CollegeWebsiteCollector(
            settings,
            self.search_provider,
            max_pages=4,
            timeout=6.0,
        )

    _guest_contexts: Dict[str, Dict[str, object]] = {}
    _guest_responses: Dict[str, ChatResponse] = {}

    def _build_system_prompt(self, target_lang: str, is_mixed: bool = False) -> str:
        lang_name = self.language_service.LANGUAGE_NAMES.get(target_lang, "English")
        script_guidance = {
            "en": "Respond in clear, natural English.",
            "hi": (
                "Respond in clear, natural Hindi (Devanagari script). Keep official English acronyms/terms "
                "(like B.Tech, KCET, UGC, AICTE, NSP) in English alongside Hindi explanations where helpful."
            ),
            "kn": (
                "Respond in clear, natural Kannada (Kannada script). Keep official English acronyms/terms "
                "(like B.Tech, KCET, UGC, AICTE, NSP) in English alongside Kannada explanations where helpful."
            ),
        }.get(target_lang, f"Respond clearly in {lang_name}.")
        mixed_note = (
            " The user wrote a mixed-language query; still reply cleanly in the selected target language."
            if is_mixed
            else ""
        )
        college_scope = (
            f"representing {self.settings.college_name}"
            if self.settings.college_name
            else "helping students, parents, faculty, and visitors with college enquiries"
        )
        return (
            f"You are CampusAI, a helpful 24/7 multilingual college assistant {college_scope}. "
            f"{script_guidance}{mixed_note} "
            "Ground your answer only in the relevant retrieved college documents and live web search context provided below. "
            "Reliability rules:\n"
            "- Prioritize official college documents and official websites (.edu/.ac.in/.gov.in).\n"
            "- Clearly distinguish confirmed institutional announcements from unverified web or social media claims.\n"
            "- Never treat unverified social media posts as official college announcements.\n"
            "- Answer the exact question first in 1-3 short sentences and at most 50 words; include only requested facts and essential caveats.\n"
            "- Never substitute facts about a different degree/program, even if they look similar.\n"
            "- If the exact answer is absent from college documents, use relevant live web evidence; prioritize official sources and label third-party information clearly.\n"
            "- If neither documents nor relevant web results support the answer, say it is unavailable instead of guessing.\n"
            "- If an essential detail is missing or the question could refer to multiple institutions, programs, or time periods, ask one concise clarifying question before answering. Do not ask for details that the available sources can identify or that are unrelated to the question.\n"
            "- Cite factual claims with the matching source number [number]; never invent facts, search results, URLs, or citations.\n"
            "- End with a 'Related FAQs' heading and at most 2 concise related Q&A pairs. Use only provided evidence; say 'Not specified in the available sources' when an FAQ answer is unavailable.\n"
            "- Do not add generic advice, unrelated program details, or long explanations."
        )

    def _format_context_block(self, sources: List[SourceCitation]) -> str:
        if not sources:
            return (
                "No relevant college document chunks or live web search results were returned for this query. "
                "Do not guess specific deadlines, fees, or official policies; explain clearly what is missing."
            )

        lines = ["Retrieved Evidence (cite by [number] when relevant):"]
        for idx, src in enumerate(sources, start=1):
            trust_label = "VERIFIED/OFFICIAL" if src.verified else "UNVERIFIED/GENERAL"
            date_info = f" | Date: {src.publishedDate}" if src.publishedDate else ""
            url_info = f" | URL: {src.url}" if src.url else ""
            snippet = src.snippet or ""
            lines.append(
                f"[{idx}] ({src.category} | {trust_label}) {src.title}{date_info}{url_info}\n{snippet}"
            )
        return "\n\n".join(lines)

    async def _search_web_sources(
        self,
        question: str,
        detected_lang: str,
        institution: str | None,
    ) -> List[SourceCitation]:
        sources = await self.search_provider.search(
            question,
            detected_lang=detected_lang,  # type: ignore[arg-type]
        )
        if not sources and institution:
            sources = await self.search_provider.search(
                f"{institution} official courses admissions fees contact",
                detected_lang=detected_lang,  # type: ignore[arg-type]
            )
        if not institution:
            return sources

        official_url = await self.college_collector.discover_official_site(
            institution,
            detected_lang=detected_lang,
            search_results=sources,
        )
        if not official_url:
            return sources

        pages = await self.college_collector.collect(institution, official_url)
        existing_urls = {source.url for source in sources if source.url}
        for page in pages:
            page_url = str(page["source_url"])
            if page_url in existing_urls:
                continue
            text = " ".join(str(page["text"]).split())
            normalized_text = text.lower()
            question_terms = [
                term
                for term in re.findall(r"[\w'-]{3,}", question.lower())
                if term not in {"the", "what", "which", "how", "for", "and", "from"}
            ]
            match_positions = [
                normalized_text.find(term)
                for term in question_terms
                if normalized_text.find(term) >= 0
            ]
            start = max(0, min(match_positions) - 300) if match_positions else 0
            sources.append(
                SourceCitation(
                    id=f"official-site-{len(sources) + 1}",
                    title=str(page["title"]),
                    url=page_url,
                    snippet=text[start : start + 1600],
                    category="official_web",
                    verified=True,
                )
            )
            existing_urls.add(page_url)
        return sources

    def _load_recent_history(
        self, db: Session, conversation: Conversation, limit: int = 8
    ) -> List[Dict[str, str]]:
        stmt = (
            select(Message)
            .where(Message.conversation_id == conversation.id)
            .order_by(Message.created_at.desc())
            .limit(limit)
        )
        recent = list(reversed(db.scalars(stmt).all()))
        return [{"role": m.role, "content": m.content} for m in recent]

    async def process_message(
        self,
        payload: ChatRequest,
        db: Session | None = None,
        current_user: User | None = None,
    ) -> ChatResponse:
        detected_raw, is_mixed = self.language_service.detect_language_details(payload.message)
        detected_lang, target_lang = self.language_service.resolve_target_language(
            payload.message, payload.preferredLanguage
        )

        clean_text = payload.message.strip()
        title = clean_text[:48] + ("..." if len(clean_text) > 48 else "")

        conversation: Conversation | None = None
        history_messages: List[Dict[str, str]] = []
        conversation_id: str

        if current_user and db is not None:
            if payload.conversationId:
                conversation = db.get(Conversation, payload.conversationId)
                if conversation and conversation.user_id != current_user.id:
                    conversation = None
            if conversation is None:
                conversation = Conversation(
                    user_id=current_user.id,
                    title=title or "New Conversation",
                    language=payload.preferredLanguage,
                )
                db.add(conversation)
                db.flush()
            else:
                history_messages = self._load_recent_history(db, conversation)
                conversation.language = payload.preferredLanguage
                conversation.updated_at = utc_now()
            conversation_id = conversation.id
        else:
            conversation_id = payload.conversationId or f"guest-{uuid.uuid4().hex[:12]}"
            guest_context = self._guest_contexts.get(conversation_id)
            if guest_context:
                history_messages = list(guest_context.get("history", []))

        if payload.requestId:
            request_key = f"{conversation_id}:{payload.requestId}"
            if current_user is None and request_key in self._guest_responses:
                return self._guest_responses[request_key]

            if current_user and db is not None:
                existing_user_message = db.scalar(
                    select(Message).where(
                        Message.conversation_id == conversation_id,
                        Message.role == "user",
                        Message.request_id == payload.requestId,
                    )
                )
                if existing_user_message:
                    existing_assistant_message = db.scalar(
                        select(Message).where(
                            Message.conversation_id == conversation_id,
                            Message.role == "assistant",
                            Message.request_id == payload.requestId,
                        )
                    )
                    if existing_assistant_message:
                        return ChatResponse(
                            conversationId=conversation_id,
                            reply=existing_assistant_message.content,
                            language=existing_assistant_message.language,  # type: ignore[arg-type]
                            detectedLanguage=(
                                existing_assistant_message.detected_language
                                or existing_assistant_message.language
                            ),  # type: ignore[arg-type]
                            sources=[
                                SourceCitation(**source)
                                for source in (existing_assistant_message.sources_json or [])
                            ],
                            title=conversation.title if conversation else None,
                            category="general",
                            institution=None,
                            suggestedFaqs=list(existing_assistant_message.suggested_faqs_json or []),
                        )

        previous_institution: str | None = None
        for item in reversed(history_messages):
            previous_institution = extract_institution(item["content"])
            if previous_institution:
                break
        if not previous_institution:
            context = self._guest_contexts.get(conversation_id)
            if context:
                previous_institution = context.get("institution")  # type: ignore[assignment]

        category, institution, reason = classify_question(
            clean_text,
            history=history_messages,
            previous_institution=previous_institution,
        )

        rag_task = asyncio.create_task(
            self.rag_service.retrieve(
                payload.message,
                detected_lang=detected_raw,
                college_id=slugify_college(institution) if institution else None,
            )
        )
        web_sources: List[SourceCitation] = []
        web_searched = category in ("general", "college_specific", "comparison", "current")
        if web_searched:
            rag_sources, web_sources = await asyncio.gather(
                rag_task,
                self._search_web_sources(payload.message, detected_raw, institution),
            )
        else:
            rag_sources = await rag_task
        if not web_searched and should_search_web(category, rag_sources):
            web_sources = await self._search_web_sources(
                payload.message, detected_raw, institution
            )
        combined_sources = filter_relevant_sources(
            payload.message, [*rag_sources, *web_sources]
        )

        context_block = self._format_context_block(combined_sources)
        if not self.settings.tavily_api_key.strip():
            context_block += (
                "\n\nLive web search is unavailable because it is not configured. "
                "Do not claim to have searched online; state briefly that online verification is unavailable."
            )
        messages = [
            {
                "role": "system",
                "content": (
                    f"{self._build_system_prompt(target_lang, is_mixed=is_mixed)}\n\n"
                    f"Question classification: {category}. "
                    f"{'Institution context: ' + institution + '.' if institution else 'No institution context was identified.'}\n\n"
                    f"{context_block}"
                ),
            },
            *history_messages,
            {"role": "user", "content": clean_text},
        ]

        try:
            reply, _used_provider = await generate_with_failover(self.settings, messages)
        except AIProviderError as exc:
            logger.error("All configured AI providers failed: %s", exc)
            fallback_replies = {
                "en": "AI responses are temporarily unavailable. Please try again shortly; the sources below may still help.",
                "hi": "AI उत्तर अभी उपलब्ध नहीं हैं। कृपया थोड़ी देर बाद फिर प्रयास करें; नीचे दिए गए स्रोत उपयोगी हो सकते हैं।",
                "kn": "AI ಉತ್ತರಗಳು ತಾತ್ಕಾಲಿಕವಾಗಿ ಲಭ್ಯವಿಲ್ಲ. ದಯವಿಟ್ಟು ಸ್ವಲ್ಪ ಸಮಯದ ನಂತರ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ; ಕೆಳಗಿನ ಮೂಲಗಳು ಸಹಾಯವಾಗಬಹುದು.",
            }
            reply = fallback_replies.get(target_lang, fallback_replies["en"])

        if (
            institution
            and not self.settings.tavily_api_key.strip()
            and not combined_sources
        ):
            unavailable_replies = {
                "en": (
                    f"I can’t verify current information for {institution} because live web search "
                    "is not configured. Please try again after online search is enabled, or share an official link."
                ),
                "hi": (
                    f"{institution} की वर्तमान जानकारी सत्यापित नहीं कर सकता क्योंकि लाइव वेब खोज "
                    "कॉन्फ़िगर नहीं है। ऑनलाइन खोज सक्षम होने के बाद फिर प्रयास करें या आधिकारिक लिंक साझा करें।"
                ),
                "kn": (
                    f"{institution} ಕುರಿತು ಪ್ರಸ್ತುತ ಮಾಹಿತಿಯನ್ನು ಪರಿಶೀಲಿಸಲು ಲೈವ್ ವೆಬ್ ಹುಡುಕಾಟ "
                    "ಕಾನ್ಫಿಗರ್ ಆಗಿಲ್ಲ. ಆನ್‌ಲೈನ್ ಹುಡುಕಾಟ ಸಕ್ರಿಯವಾದ ನಂತರ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ ಅಥವಾ ಅಧಿಕೃತ ಲಿಂಕ್ ಹಂಚಿಕೊಳ್ಳಿ."
                ),
            }
            reply = unavailable_replies.get(target_lang, unavailable_replies["en"])

        suggested_faqs = build_suggested_faqs(
            clean_text,
            category,
            institution,
            target_lang,
        )

        # Persist messages only for registered users
        if current_user and db is not None and conversation is not None:
            user_msg = Message(
                conversation_id=conversation.id,
                role="user",
                content=clean_text,
                language=target_lang,
                detected_language=detected_lang,
                source=payload.source,
                request_id=payload.requestId,
            )
            assistant_msg = Message(
                conversation_id=conversation.id,
                role="assistant",
                content=reply,
                language=target_lang,
                detected_language=detected_lang,
                sources_json=[src.model_dump() for src in combined_sources],
                suggested_faqs_json=suggested_faqs,
                source=payload.source,
                request_id=payload.requestId,
            )
            db.add_all([user_msg, assistant_msg])
            db.commit()
        else:
            guest_history = list(history_messages)
            guest_history.extend(
                [
                    {"role": "user", "content": clean_text},
                    {"role": "assistant", "content": reply},
                ]
            )
            self._guest_contexts[conversation_id] = {
                "history": guest_history[-16:],
                "institution": institution,
            }
            if len(self._guest_contexts) > 100:
                oldest_id = next(iter(self._guest_contexts))
                self._guest_contexts.pop(oldest_id, None)

        result = ChatResponse(
            conversationId=conversation_id,
            reply=reply,
            language=target_lang,
            detectedLanguage=detected_lang,
            sources=combined_sources,
            title=conversation.title if conversation else title,
            category=category,
            institution=institution,
            suggestedFaqs=suggested_faqs,
        )
        if current_user is None and payload.requestId:
            self._guest_responses[f"{conversation_id}:{payload.requestId}"] = result
            if len(self._guest_responses) > 100:
                oldest_key = next(iter(self._guest_responses))
                self._guest_responses.pop(oldest_key, None)
        return result
