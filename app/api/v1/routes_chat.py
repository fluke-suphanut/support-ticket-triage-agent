from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.agent.orchestrator import run_turn
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.memory_store import get_conversation

router = APIRouter(prefix="/v1", tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    """
    Chat-style endpoint:
    - Accepts a single user message per request
    - Runs the agent triage + tools + decision + reply
    - Returns structured triage + next_action + reply
    """
    try:
        return run_turn(
            conversation_id=req.conversation_id,
            customer_id=req.customer_id,
            message=req.message,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/conversations/{conversation_id}")
def get_conversation_state(conversation_id: str):
    """
    Return the full conversation state from the in-memory store.
    """
    state = get_conversation(conversation_id)
    if state is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return state
