from typing import Callable

from app.state_manager import AssistantStateManager
from app.conversation_manager import ConversationManager


class AssistantController:
    """Coordinates listener callbacks, conversation state, and UI state."""

    def __init__(
        self,
        on_status: Callable[[str, str], None],
        on_result: Callable[[dict], None],
        on_error: Callable[[str], None],
    ) -> None:
        self.state = AssistantStateManager()
        self.conversation = ConversationManager()
        self.on_status = on_status
        self.on_result = on_result
        self.on_error = on_error

    def update_status(self, name: str, message: str) -> None:
        self.state.set(name, message)
        self.on_status(name, message)

    def display_result(self, data: dict) -> None:
        transcript = data.get("transcript", "")
        reply = data.get("reply", "")
        language = data.get("language", "en")
        sources = data.get("sources") or []
        if transcript:
            self.conversation.add_turn("user", transcript, language, [])
        if reply:
            self.conversation.add_turn("assistant", reply, language, sources)
        conversation_id = data.get("conversationId")
        if conversation_id:
            self.conversation.set_conversation_id(conversation_id)
        self.on_result(data)

    def display_error(self, message: str) -> None:
        self.state.set("error", message)
        self.on_error(message)
