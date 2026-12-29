from datetime import datetime
from typing import List, Literal, Optional
from pydantic import BaseModel, EmailStr, Field

LanguageCode = Literal["auto", "en", "hi", "kn"]
ResolvedLanguage = Literal["en", "hi", "kn"]
VoiceGender = Literal["female", "male"]
SpeechStyle = Literal["natural", "friendly", "professional", "calm", "energetic"]
SourceCategory = Literal["college_doc", "official_web", "web", "social"]
QuestionCategory = Literal["general", "college_specific", "follow_up", "comparison", "current"]


class SourceCitation(BaseModel):
    id: str
    title: str
    url: Optional[str] = None
    snippet: Optional[str] = None
    publishedDate: Optional[str] = None
    category: SourceCategory = "web"
    verified: bool = False


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    conversationId: Optional[str] = None
    preferredLanguage: LanguageCode = "auto"
    source: Literal["browser", "desktop", "api"] = "browser"
    requestId: Optional[str] = Field(default=None, max_length=64)


class ChatResponse(BaseModel):
    conversationId: str
    reply: str
    language: ResolvedLanguage
    detectedLanguage: ResolvedLanguage
    sources: List[SourceCitation] = []
    title: Optional[str] = None
    category: QuestionCategory = "general"
    institution: Optional[str] = None
    suggestedFaqs: List[str] = []


class ChatMessageSchema(BaseModel):
    id: str
    role: Literal["user", "assistant"]
    content: str
    language: ResolvedLanguage
    detectedLanguage: Optional[ResolvedLanguage] = None
    sources: List[SourceCitation] = []
    suggestedFaqs: List[str] = []
    source: Literal["browser", "desktop", "api"] = "browser"
    createdAt: datetime


class ConversationSummarySchema(BaseModel):
    id: str
    title: str
    updatedAt: datetime
    language: LanguageCode


class ConversationDetailSchema(ConversationSummarySchema):
    messages: List[ChatMessageSchema] = []


class UserRegisterRequest(BaseModel):
    fullName: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    preferredLanguage: LanguageCode = "auto"


class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class UserRefreshRequest(BaseModel):
    refreshToken: str = Field(..., min_length=1)


class UserProfileUpdateRequest(BaseModel):
    fullName: Optional[str] = Field(default=None, min_length=2, max_length=100)
    preferredLanguage: Optional[LanguageCode] = None


class UserProfileSchema(BaseModel):
    id: str
    fullName: str
    email: EmailStr
    preferredLanguage: LanguageCode
    createdAt: datetime


class AuthResponse(BaseModel):
    accessToken: str
    user: UserProfileSchema


class DesktopAuthResponse(BaseModel):
    accessToken: str
    refreshToken: str
    user: UserProfileSchema


class TTSRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=4000)
    language: ResolvedLanguage = "en"
    gender: VoiceGender = "female"
    style: SpeechStyle = "natural"
    speed: float = Field(default=1.0, ge=0.25, le=4.0)
    pitch: float = Field(default=1.0, ge=0.5, le=2.0)


class HealthResponse(BaseModel):
    status: str
    appName: str
    aiProvider: str
    searchProvider: str
    embeddingProvider: str
    phaseReady: dict
