from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from app.schemas.triage import TriageResult, NextAction
from app.schemas.tools import ToolResult


class ChatRequest(BaseModel):
    conversation_id: str = Field(..., description="Conversation/thread identifier")
    customer_id: str = Field(..., description="Customer identifier")
    message: str = Field(..., min_length=1, description="User message text")


class ChatResponse(BaseModel):
    conversation_id: str

    triage: TriageResult = Field(
        ..., description="Triage classification + extracted fields"
    )

    tools_used: List[ToolResult] = Field(
        default_factory=list,
        description="Tools invoked during this turn (must be >= 2 by assignment)",
    )

    next_action: NextAction = Field(..., description="Agent decision for next step")
    route_team: Optional[str] = Field(
        default=None, description="If routed, which team should handle it"
    )

    reply: str = Field(..., description="Assistant reply text")

    # Optional debug metadata
    debug: Optional[Dict[str, Any]] = Field(
        default=None, description="Optional debug info (scores, matched keywords, etc.)"
    )
