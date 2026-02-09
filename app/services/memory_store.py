from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Any, Dict, List, Optional

from app.core.logging import get_logger

logger = get_logger(__name__)


@dataclass
class ConversationState:
    """
    In-memory conversation state.
    Suitable for homework / demo. In production you would use DB or Redis.
    """

    conversation_id: str
    customer_id: str
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat() + "Z")
    updated_at: str = field(default_factory=lambda: datetime.utcnow().isoformat() + "Z")

    # Raw message history
    messages: List[Dict[str, Any]] = field(default_factory=list)

    # Agent outputs
    last_triage: Optional[Dict[str, Any]] = None
    last_tools_used: List[Dict[str, Any]] = field(default_factory=list)
    last_next_action: Optional[str] = None
    last_reply: Optional[str] = None

    # Optional summary
    summary: Optional[str] = None

    def touch(self) -> None:
        self.updated_at = datetime.utcnow().isoformat() + "Z"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# In-process store
_STORE: Dict[str, ConversationState] = {}


def reset_store() -> None:
    """For tests."""
    _STORE.clear()


def get_or_create(conversation_id: str, customer_id: str) -> ConversationState:
    """
    Get existing conversation by id, or create a new one.
    If a conversation exists, customer_id is not overwritten (but we log if mismatch).
    """
    if conversation_id in _STORE:
        state = _STORE[conversation_id]
        if state.customer_id != customer_id:
            logger.warning(
                f"conversation_id={conversation_id} has customer_id={state.customer_id} "
                f"but request has customer_id={customer_id}"
            )
        return state

    state = ConversationState(conversation_id=conversation_id, customer_id=customer_id)
    _STORE[conversation_id] = state
    logger.info(f"Created conversation: {conversation_id} for customer: {customer_id}")
    return state


def append_message(
    conversation_id: str, customer_id: str, role: str, text: str
) -> ConversationState:
    """
    Append a message to a conversation.
    role: "user" | "assistant" | "system" (we mainly use user/assistant)
    """
    state = get_or_create(conversation_id, customer_id)
    state.messages.append(
        {
            "role": role,
            "text": text,
            "timestamp": datetime.utcnow().isoformat() + "Z",
        }
    )
    state.touch()
    return state


def update_agent_output(
    conversation_id: str,
    customer_id: str,
    triage: Optional[Dict[str, Any]] = None,
    tools_used: Optional[List[Dict[str, Any]]] = None,
    next_action: Optional[str] = None,
    reply: Optional[str] = None,
    summary: Optional[str] = None,
) -> ConversationState:
    """
    Save agent outputs into conversation state.
    """
    state = get_or_create(conversation_id, customer_id)

    if triage is not None:
        state.last_triage = triage
    if tools_used is not None:
        state.last_tools_used = tools_used
    if next_action is not None:
        state.last_next_action = next_action
    if reply is not None:
        state.last_reply = reply
    if summary is not None:
        state.summary = summary

    state.touch()
    return state


def get_conversation(conversation_id: str) -> Optional[Dict[str, Any]]:
    """
    Return conversation state as dict or None if not found.
    """
    state = _STORE.get(conversation_id)
    return state.to_dict() if state else None


def list_conversations() -> List[Dict[str, Any]]:
    """
    Useful for debugging/demo.
    """
    return [s.to_dict() for s in _STORE.values()]
