from __future__ import annotations

from app.agent.orchestrator import run_turn
from app.services.memory_store import reset_store


def test_agent_flow_calls_two_tools_and_returns_response():
    reset_store()

    resp = run_turn(
        conversation_id="conv_agent_001",
        customer_id="cust_001",
        message="ผมเห็น pending charge 3 รายการแล้ว แต่ยังไม่ได้ Pro access ช่วยตรวจสอบด่วนครับ",
    )

    # basic response fields
    assert resp.conversation_id == "conv_agent_001"
    assert resp.reply and isinstance(resp.reply, str)

    # triage fields
    assert resp.triage.urgency in ("critical", "high", "medium", "low")
    assert resp.triage.issue_type and isinstance(resp.triage.issue_type, str)
    assert resp.triage.product and isinstance(resp.triage.product, str)
    assert resp.triage.sentiment in ("angry", "frustrated", "neutral", "happy")

    # must use
    assert isinstance(resp.tools_used, list)
    assert len(resp.tools_used) >= 2
    tool_names = [t.tool_name for t in resp.tools_used]
    assert "customer_history" in tool_names
    assert "kb_search" in tool_names

    # next action must be one of the allowed enum values
    assert resp.next_action in (
        "auto_respond",
        "route_to_specialist",
        "escalate_to_human",
    )


def test_agent_multi_turn_increases_urgency_when_threatening_dispute():
    reset_store()

    # First message
    resp1 = run_turn(
        conversation_id="conv_agent_002",
        customer_id="cust_001",
        message="อัปเกรดเป็น Pro ไม่ได้และเห็น pending charge 2 รายการครับ",
    )

    # Second message adds stronger escalation signal
    resp2 = run_turn(
        conversation_id="conv_agent_002",
        customer_id="cust_001",
        message="ถ้ายังไม่คืนเงินวันนี้ ผมจะ dispute กับธนาคารแล้วนะครับ",
    )

    # Should be high or critical
    assert resp2.triage.urgency in ("high", "critical")
    assert resp2.next_action in ("route_to_specialist", "escalate_to_human")
