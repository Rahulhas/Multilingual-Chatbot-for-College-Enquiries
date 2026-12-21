from dataclasses import dataclass, field
from typing import Optional


@dataclass
class ConversationTurn:
    role: str
    content: str
    language: str = "en"
    sources: list = field(default_factory=list)


class ConversationManager:
    """Tracks the active desktop conversation and delegates persistence to Backend APIs."""

    def __init__(self) -> None:
        self.conversation_id: Optional[str] = None
        self.turns: list[ConversationTurn] = []

    def set_conversation_id(self, conversation_id: Optional[str]) -> None:
        self.conversation_id = conversation_id

    def add_turn(self, role: str, content: str, language: str = "en", sources: list | None = None) -> None:
        self.turns.append(
            ConversationTurn(
                role=role,
                content=content,
                language=language,
                sources=sources or [],
            )
        )

    def clear(self) -> None:
        self.conversation_id = None
        self.turns.clear()
