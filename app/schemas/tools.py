from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


# Generic tool definitions


class ToolSpec(BaseModel):
    """
    Tool metadata exposed to the agent.
    """

    name: str = Field(..., description="Unique tool name")
    description: str = Field(..., description="What this tool does")
    args_schema: Dict[str, Any] = Field(
        ..., description="JSON-schema-like definition of accepted arguments"
    )


class ToolCall(BaseModel):
    """
    A single tool invocation requested by the agent.
    """

    tool_name: str = Field(..., description="Name of the tool to call")
    arguments: Dict[str, Any] = Field(default_factory=dict)


class ToolResult(BaseModel):
    """
    Result returned from a tool execution.
    """

    tool_name: str
    success: bool
    data: Optional[Any] = None
    error: Optional[str] = None


# Tool-specific arguments


class CustomerHistoryArgs(BaseModel):
    customer_id: str = Field(..., description="Customer identifier")


class KBSearchArgs(BaseModel):
    query: str = Field(
        ..., description="Search query extracted from the ticket/message"
    )
    top_k: int = Field(
        default=3, ge=1, le=5, description="Number of KB entries to return"
    )


# Tool-specific results


class CustomerHistoryResult(BaseModel):
    customer_id: str
    plan: str
    region: str
    seats: int
    tenure_months: int
    previous_tickets: int
    flags: Dict[str, Any] = Field(default_factory=dict)
    notes: Optional[str] = None


class KBSearchItem(BaseModel):
    id: str
    title: str
    snippet: str
    source: str = Field(..., description="faq or doc")


class KBSearchResult(BaseModel):
    query: str
    results: List[KBSearchItem]
