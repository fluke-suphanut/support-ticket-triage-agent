from __future__ import annotations

from enum import Enum
from pydantic import BaseModel, Field


class Urgency(str, Enum):
    critical = "critical"
    high = "high"
    medium = "medium"
    low = "low"


class Sentiment(str, Enum):
    angry = "angry"
    frustrated = "frustrated"
    neutral = "neutral"
    happy = "happy"


class NextAction(str, Enum):
    auto_respond = "auto_respond"
    route_to_specialist = "route_to_specialist"
    escalate_to_human = "escalate_to_human"


class TriageResult(BaseModel):
    """
    Core triage fields required by the assignment.
    """

    urgency: Urgency = Field(..., description="Ticket urgency level")
    product: str = Field(
        ...,
        description="Product or plan involved (e.g., Pro upgrade, Enterprise login)",
    )
    issue_type: str = Field(
        ..., description="Normalized issue type key (used for routing)"
    )
    sentiment: Sentiment = Field(
        ..., description="Customer sentiment inferred from messages"
    )

    # Extra optional metadata useful for extensibility
    language: str | None = Field(
        default=None, description="Detected language, e.g., en/th"
    )
    confidence: float | None = Field(
        default=None, ge=0.0, le=1.0, description="Optional confidence score for triage"
    )
