from __future__ import annotations

from typing import Any, Dict, Optional, Tuple

from app.core.logging import get_logger
from app.schemas.triage import NextAction, Urgency
from app.services.data_loader import load_specialist_map

logger = get_logger(__name__)


def _get_routing(issue_type: str) -> Dict[str, Any] | None:
    m = load_specialist_map()
    return m.get(issue_type)


def decide_next_action(
    triage: Dict[str, Any],
    customer_profile: Dict[str, Any] | None = None,
) -> Tuple[NextAction, Optional[str], str]:
    """
    Decide next action for the ticket.

    Inputs:
      - triage dict: urgency/product/issue_type/sentiment/language
      - customer_profile (mock customer history)

    Returns:
      - next_action (enum)
      - route_team (str | None)
      - rationale (short explanation)
    """
    urgency = triage.get("urgency", "low")
    issue_type = triage.get("issue_type", "general_product_question")

    plan = (customer_profile or {}).get("plan", "unknown")
    seats = int((customer_profile or {}).get("seats", 1) or 1)
    flags = (customer_profile or {}).get("flags", {}) or {}

    routing = _get_routing(issue_type) or {}
    team = routing.get("team")
    mapped_priority = (routing.get("priority") or "").lower()

    # Hard rules

    # escalate immediately
    if urgency == Urgency.critical.value and (
        plan == "enterprise" or seats >= 20 or flags.get("vip") is True
    ):
        rationale = "Critical issue for enterprise/VIP customer with high impact. Escalate immediately."
        return NextAction.escalate_to_human, team or "infra-oncall", rationale

    # Critical mapped issues
    if urgency == Urgency.critical.value or mapped_priority == "critical":
        rationale = (
            "Critical severity or mapped as critical. Needs immediate human attention."
        )
        return NextAction.escalate_to_human, team, rationale

    # Billing duplicate charges often high-risk
    if issue_type == "billing_duplicate_charges":
        if urgency == Urgency.high.value:
            rationale = "Multiple charges reported with high urgency. Route to billing specialist with priority."
            return NextAction.route_to_specialist, team or "billing-support", rationale
        rationale = "Multiple charges reported. Route to billing specialist."
        return NextAction.route_to_specialist, team or "billing-support", rationale

    # Infra server errors
    if issue_type in ("infra_login_error_500", "infra_region_outage_suspected"):
        rationale = "Server-side access issue requires infra investigation."
        return NextAction.route_to_specialist, team or "infra-oncall", rationale

    # Default routing by map
    if team:
        if mapped_priority in ("high", "medium"):
            rationale = "Issue mapped to specialist team."
            return NextAction.route_to_specialist, team, rationale

    # Auto-respond cases
    rationale = "Non-urgent or informational request; can auto-respond with guidance."
    return NextAction.auto_respond, team, rationale
