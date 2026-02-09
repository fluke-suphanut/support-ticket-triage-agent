from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app
from app.services.memory_store import reset_store

client = TestClient(app)


def test_healthcheck():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_chat_endpoint_returns_expected_shape_and_tools():
    reset_store()

    payload = {
        "conversation_id": "conv_api_001",
        "customer_id": "cust_002",
        "message": "ตอนนี้เข้าใช้งานไม่ได้ ขึ้น error 500 ทุกเครื่อง และมี demo วันนี้บ่าย ช่วยเช็คให้หน่อยครับ region Asia",
    }

    r = client.post("/v1/chat", json=payload)
    assert r.status_code == 200
    data = r.json()

    # basic keys
    assert data["conversation_id"] == "conv_api_001"
    assert "triage" in data
    assert "tools_used" in data
    assert "next_action" in data
    assert "reply" in data

    # triage fields
    triage = data["triage"]
    assert triage["urgency"] in ["critical", "high", "medium", "low"]
    assert isinstance(triage["product"], str)
    assert isinstance(triage["issue_type"], str)
    assert triage["sentiment"] in ["angry", "frustrated", "neutral", "happy"]

    # tools must be
    tools = data["tools_used"]
    assert isinstance(tools, list)
    assert len(tools) >= 2
    tool_names = [t["tool_name"] for t in tools]
    assert "customer_history" in tool_names
    assert "kb_search" in tool_names


def test_get_conversation_state():
    reset_store()

    payload = {
        "conversation_id": "conv_api_002",
        "customer_id": "cust_001",
        "message": "ผมเห็น pending charge 3 รายการ แต่ยังไม่ได้ Pro access ครับ",
    }

    r1 = client.post("/v1/chat", json=payload)
    assert r1.status_code == 200

    r2 = client.get("/v1/conversations/conv_api_002")
    assert r2.status_code == 200
    state = r2.json()

    assert state["conversation_id"] == "conv_api_002"
    assert state["customer_id"] == "cust_001"
    assert isinstance(state["messages"], list)
    assert len(state["messages"]) >= 2
    assert "last_triage" in state
    assert "last_next_action" in state
    assert "last_reply" in state
