from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from app.core.config import settings
from app.core.logging import get_logger
from app.schemas.chat import ChatResponse
from app.schemas.tools import ToolCall, ToolResult
from app.schemas.triage import NextAction, TriageResult
from app.services.data_loader import get_customer_profile, load_specialist_map
from app.services.memory_store import append_message, get_or_create, update_agent_output
from app.tools.registry import run_tools
from app.agent.prompt import SYSTEM_PROMPT
from app.agent.rules import rule_based_triage
from app.agent.decision import decide_next_action
from app.services.llm import LLMClient

logger = get_logger(__name__)


def _build_kb_query(message: str, triage: Dict[str, Any]) -> str:
    """
    Build a simple KB query from message + inferred issue_type/product.
    """
    parts = [message]
    if triage.get("issue_type"):
        parts.append(str(triage["issue_type"]))
    if triage.get("product"):
        parts.append(str(triage["product"]))
    return " | ".join(parts)[:500]


def _template_reply(
    triage: Dict[str, Any],
    tools: List[ToolResult],
    next_action: NextAction,
    route_team: Optional[str],
) -> str:
    """
    Fallback reply generator (when no LLM or when LLM output invalid).
    Keeps it short + action-oriented.
    """
    lang = "th"
    urgency = triage.get("urgency", "low")
    issue_type = triage.get("issue_type", "general_product_question")

    kb_snippet = None
    for t in tools:
        if t.tool_name == "kb_search" and t.success and isinstance(t.data, dict):
            results = t.data.get("results") or []
            if results:
                kb_snippet = results[0].get("snippet")
                break

    if lang in ("th", "mixed"):
        base = "ขออภัยในความไม่สะดวกครับ"
        if urgency in ("critical", "high"):
            base += " รับเรื่องด่วนให้แล้ว"
        if next_action == NextAction.escalate_to_human:
            base += " กำลังประสานทีมให้ตรวจสอบทันที"
        elif next_action == NextAction.route_to_specialist:
            base += f" กำลังส่งต่อให้ทีมที่เกี่ยวข้อง ({route_team})"
        else:
            base += " เดี๋ยวขอแนะนำแนวทางเบื้องต้น"

        extra = ""
        if "billing" in issue_type:
            extra = "ขอรบกวนส่งเวลาเกิดเหตุ/ยอดเงิน และเลข 4 ตัวท้ายของบัตร (ไม่ต้องส่งเลขเต็ม) เพื่อให้ทีมตรวจสอบรายการได้เร็วขึ้นครับ"
        elif "infra" in issue_type:
            extra = "รบกวนส่งช่วงเวลาเกิดปัญหา, region, และภาพหน้าจอ error (ถ้ามี) เพื่อให้ทีม infra ตรวจสอบได้เร็วขึ้นครับ"
        elif "dark_mode" in issue_type:
            extra = "รบกวนแจ้งเวอร์ชันแอปและ macOS ที่ใช้อยู่ เพื่อช่วยตรวจสอบปัญหา theme ได้ครับ"

        if kb_snippet:
            extra2 = f"\n\nข้อมูลอ้างอิง: {kb_snippet}"
        else:
            extra2 = ""

        return f"{base}\n{extra}{extra2}".strip()

    base = "Sorry for the trouble."
    if urgency in ("critical", "high"):
        base += " I’m treating this as urgent."
    if next_action == NextAction.escalate_to_human:
        base += " I’m escalating this to a human agent right away."
    elif next_action == NextAction.route_to_specialist:
        base += f" I’m routing this to the right team ({route_team})."
    else:
        base += " Here are the next best steps."

    extra = ""
    if "billing" in issue_type:
        extra = "Please share the timestamps/amounts and the last 4 digits of the card (do not share full card details) so we can investigate and reverse any duplicate charges."
    elif "infra" in issue_type:
        extra = "Please share the timeframe, region, and any screenshots or request IDs so infra can investigate quickly."
    elif "dark_mode" in issue_type:
        extra = "Please share your app version and OS version so we can confirm whether this is a rollout/flag issue or a bug."

    if kb_snippet:
        extra2 = f"\n\nReference: {kb_snippet}"
    else:
        extra2 = ""

    return f"{base}\n{extra}{extra2}".strip()


def _validate_llm_output(out: Dict[str, Any]) -> bool:
    """
    Minimal sanity check for LLM JSON.
    """
    if not isinstance(out, dict):
        return False
    if (
        "triage" not in out
        or "tool_calls" not in out
        or "decision" not in out
        or "reply" not in out
    ):
        return False
    if not isinstance(out.get("tool_calls"), list) or len(out["tool_calls"]) < 2:
        return False
    return True


def run_turn(conversation_id: str, customer_id: str, message: str) -> ChatResponse:
    """
    Main entrypoint used by the API.
    """
    # Ensure state exists
    state = get_or_create(conversation_id, customer_id)

    # Store user message
    append_message(conversation_id, customer_id, role="user", text=message)

    customer_profile = get_customer_profile(customer_id)

    triage: Dict[str, Any] = {}
    tool_calls: List[ToolCall] = []
    decision_next: NextAction
    route_team: Optional[str] = None
    reply: str = ""
    tools_used: List[ToolResult] = []
    debug: Dict[str, Any] = {"mode": "rules"}  # default

    # Try LLM
    llm_out: Optional[Dict[str, Any]] = None
    if settings.use_llm:
        try:
            debug["mode"] = "llm"
            client = LLMClient()
            # Provide compact context: include last few messages + current message
            context_messages = state.messages[-6:]
            context_text = "\n".join(
                [f"{m.get('role')}: {m.get('text')}" for m in context_messages]
            )
            user_payload = f"customer_id={customer_id}\n\nConversation context:\n{context_text}\n\nLatest user message:\n{message}"

            llm_out = client.chat_json(SYSTEM_PROMPT, user_payload)
            if not _validate_llm_output(llm_out):
                raise ValueError("LLM output failed validation")
        except Exception as e:
            logger.warning(f"LLM failed, fallback to rules: {e}")
            debug["mode"] = "rules"
            llm_out = None

    # Triage
    if llm_out:
        triage = llm_out["triage"] or {}
        # Force required two tools regardless of LLM suggestion
        tool_calls = [
            ToolCall(
                tool_name="customer_history", arguments={"customer_id": customer_id}
            ),
            ToolCall(
                tool_name="kb_search",
                arguments={"query": _build_kb_query(message, triage), "top_k": 3},
            ),
        ]
        # LLM decision is advisory
    else:
        triage = rule_based_triage(
            message=message,
            customer_profile=customer_profile,
            conversation_messages=state.messages,
        )
        tool_calls = [
            ToolCall(
                tool_name="customer_history", arguments={"customer_id": customer_id}
            ),
            ToolCall(
                tool_name="kb_search",
                arguments={"query": _build_kb_query(message, triage), "top_k": 3},
            ),
        ]

    # Run tools
    tools_used = run_tools(tool_calls)

    for tr in tools_used:
        if (
            tr.tool_name == "customer_history"
            and tr.success
            and isinstance(tr.data, dict)
        ):
            # Keep the raw profile for decision making
            debug["customer_history"] = tr.data

    # Decide next action
    decision_next, route_team, rationale = decide_next_action(
        triage, customer_profile=customer_profile
    )
    debug["decision_rationale"] = rationale

    # If we have specialist mapping
    specialist_map = load_specialist_map()
    mapped = specialist_map.get(triage.get("issue_type", ""))
    if mapped and not route_team:
        route_team = mapped.get("team")

    # Generate reply
    if (
        llm_out
        and isinstance(llm_out.get("reply"), str)
        and llm_out.get("reply").strip()
    ):
        # Use LLM reply
        reply = llm_out["reply"].strip()
    else:
        reply = _template_reply(triage, tools_used, decision_next, route_team)

    # Store assistant reply in memory
    append_message(conversation_id, customer_id, role="assistant", text=reply)

    # Persist agent output in state
    update_agent_output(
        conversation_id,
        customer_id,
        triage=triage,
        tools_used=[t.model_dump() for t in tools_used],
        next_action=decision_next.value,
        reply=reply,
    )

    # Build response schema
    triage_model = TriageResult(**triage)

    return ChatResponse(
        conversation_id=conversation_id,
        triage=triage_model,
        tools_used=tools_used,
        next_action=decision_next,
        route_team=route_team,
        reply=reply,
        debug=debug,
    )
