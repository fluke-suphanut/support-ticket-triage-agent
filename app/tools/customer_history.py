# app/tools/customer_history.py

from __future__ import annotations

from typing import Any, Dict

from app.core.logging import get_logger
from app.schemas.tools import (
    CustomerHistoryArgs,
    CustomerHistoryResult,
    ToolResult,
)
from app.services.data_loader import get_customer_profile

logger = get_logger(__name__)


def customer_history_tool(arguments: Dict[str, Any]) -> ToolResult:
    """
    Tool: customer_history
    Fetch customer profile + lightweight "history" fields from mock data.
    """
    try:
        args = CustomerHistoryArgs(**arguments)
    except Exception as e:
        return ToolResult(
            tool_name="customer_history", success=False, error=f"Invalid args: {e}"
        )

    profile = get_customer_profile(args.customer_id)
    if profile is None:
        return ToolResult(
            tool_name="customer_history",
            success=False,
            error=f"Customer not found: {args.customer_id}",
        )

    # Build a stable, minimal result for the agent
    result = CustomerHistoryResult(
        customer_id=profile.get("customer_id", args.customer_id),
        plan=profile.get("plan", "unknown"),
        region=profile.get("region", "unknown"),
        seats=int(profile.get("seats", 1)),
        tenure_months=int(profile.get("tenure_months", 0)),
        previous_tickets=int(profile.get("previous_tickets", 0)),
        flags=profile.get("flags", {}) or {},
        notes=profile.get("notes"),
    )

    logger.info(
        f"customer_history: customer_id={result.customer_id} plan={result.plan} "
        f"region={result.region} seats={result.seats}"
    )

    return ToolResult(
        tool_name="customer_history", success=True, data=result.model_dump()
    )
