from __future__ import annotations

from app.schemas.tools import ToolCall
from app.tools.registry import run_tools


def test_customer_history_tool_success():
    results = run_tools(
        [ToolCall(tool_name="customer_history", arguments={"customer_id": "cust_001"})]
    )
    assert len(results) == 1
    r = results[0]
    assert r.tool_name == "customer_history"
    assert r.success is True
    assert isinstance(r.data, dict)
    assert r.data["customer_id"] == "cust_001"
    assert "plan" in r.data
    assert "region" in r.data


def test_kb_search_tool_success():
    results = run_tools(
        [
            ToolCall(
                tool_name="kb_search",
                arguments={"query": "error 500 region asia", "top_k": 3},
            )
        ]
    )
    assert len(results) == 1
    r = results[0]
    assert r.tool_name == "kb_search"
    assert r.success is True
    assert isinstance(r.data, dict)
    assert r.data["query"] == "error 500 region asia"
    assert "results" in r.data
    assert isinstance(r.data["results"], list)
    assert len(r.data["results"]) >= 1


def test_unknown_tool_blocked():
    results = run_tools(
        [ToolCall(tool_name="delete_database", arguments={"confirm": True})]
    )
    assert len(results) == 1
    r = results[0]
    assert r.success is False
    assert "not allowed" in (r.error or "").lower()
