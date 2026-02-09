# app/tools/registry.py

from __future__ import annotations

from typing import Any, Callable, Dict, List

from app.core.logging import get_logger
from app.schemas.tools import (
    ToolCall,
    ToolResult,
    ToolSpec,
    CustomerHistoryArgs,
    KBSearchArgs,
)
from app.tools.customer_history import customer_history_tool
from app.tools.kb_search import kb_search_tool

logger = get_logger(__name__)

ToolFn = Callable[[Dict[str, Any]], ToolResult]


# -------------------------
# Tool allowlist registry
# -------------------------

_TOOL_IMPLS: Dict[str, ToolFn] = {
    "customer_history": customer_history_tool,
    "kb_search": kb_search_tool,
}

_TOOL_SPECS: List[ToolSpec] = [
    ToolSpec(
        name="customer_history",
        description="Fetch customer profile and support history from mock data (plan, region, seats, tenure, flags).",
        args_schema=CustomerHistoryArgs.model_json_schema(),
    ),
    ToolSpec(
        name="kb_search",
        description="Search the mock knowledge base (FAQ + docs) and return top matches for answering or routing.",
        args_schema=KBSearchArgs.model_json_schema(),
    ),
]


def list_tool_specs() -> List[ToolSpec]:
    """
    Expose tool definitions (schema + descriptions).
    Useful for the agent prompt / debugging.
    """
    return _TOOL_SPECS


def is_allowed_tool(tool_name: str) -> bool:
    return tool_name in _TOOL_IMPLS


def dispatch_tool_call(call: ToolCall) -> ToolResult:
    """
    Execute a tool call safely via allowlist.
    """
    tool_name = call.tool_name.strip()

    if not is_allowed_tool(tool_name):
        logger.warning(f"Blocked unknown tool: {tool_name}")
        return ToolResult(
            tool_name=tool_name,
            success=False,
            error=f"Tool not allowed: {tool_name}",
        )

    impl = _TOOL_IMPLS[tool_name]

    try:
        result = impl(call.arguments or {})
        # Ensure tool_name is consistent
        result.tool_name = tool_name
        return result
    except Exception as e:
        logger.exception(f"Tool execution failed: {tool_name}")
        return ToolResult(tool_name=tool_name, success=False, error=str(e))


def run_tools(calls: List[ToolCall]) -> List[ToolResult]:
    """
    Convenience helper for the agent: run multiple tools sequentially.
    """
    results: List[ToolResult] = []
    for c in calls:
        results.append(dispatch_tool_call(c))
    return results
