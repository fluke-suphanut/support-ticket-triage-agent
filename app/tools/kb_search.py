# app/tools/kb_search.py

from __future__ import annotations

import re
from typing import Any, Dict, List, Tuple

from app.core.logging import get_logger
from app.schemas.tools import (
    KBSearchArgs,
    KBSearchItem,
    KBSearchResult,
    ToolResult,
)
from app.services.data_loader import load_kb

logger = get_logger(__name__)


def _tokenize(text: str) -> List[str]:
    text = text.lower()
    # keep simple: words + numbers
    return re.findall(r"[a-z0-9]+", text)


def _score_entry(
    query_tokens: List[str], title: str, tags: List[str], body_or_answer: str
) -> int:
    """
    Very simple scoring:
    - token match in title: +3
    - token match in tags:  +2
    - token match in body:  +1
    """
    title_tokens = set(_tokenize(title))
    tag_tokens = set(_tokenize(" ".join(tags or [])))
    body_tokens = set(_tokenize(body_or_answer))

    score = 0
    for t in query_tokens:
        if t in title_tokens:
            score += 3
        if t in tag_tokens:
            score += 2
        if t in body_tokens:
            score += 1
    return score


def _make_snippet(text: str, max_len: int = 220) -> str:
    text = (text or "").strip().replace("\n", " ")
    if len(text) <= max_len:
        return text
    return text[: max_len - 3] + "..."


def kb_search_tool(arguments: Dict[str, Any]) -> ToolResult:
    """
    Tool: kb_search
    Search mock KB (faq.json + docs.json) using lightweight keyword scoring.
    """
    try:
        args = KBSearchArgs(**arguments)
    except Exception as e:
        return ToolResult(
            tool_name="kb_search", success=False, error=f"Invalid args: {e}"
        )

    query = args.query.strip()
    if not query:
        return ToolResult(
            tool_name="kb_search", success=False, error="Query must not be empty"
        )

    faq, docs = load_kb()
    query_tokens = _tokenize(query)

    scored: List[Tuple[int, KBSearchItem]] = []

    # Search FAQ
    for item in faq:
        title = item.get("title", "")
        tags = item.get("tags", []) or []
        answer = item.get("answer", "")
        score = _score_entry(query_tokens, title, tags, answer)
        if score > 0:
            scored.append(
                (
                    score,
                    KBSearchItem(
                        id=item.get("id", "unknown"),
                        title=title,
                        snippet=_make_snippet(answer),
                        source="faq",
                    ),
                )
            )

    # Search Docs
    for item in docs:
        title = item.get("title", "")
        tags = item.get("tags", []) or []
        body = item.get("body", "")
        score = _score_entry(query_tokens, title, tags, body)
        if score > 0:
            scored.append(
                (
                    score,
                    KBSearchItem(
                        id=item.get("id", "unknown"),
                        title=title,
                        snippet=_make_snippet(body),
                        source="doc",
                    ),
                )
            )

    # sort by score desc
    scored.sort(key=lambda x: x[0], reverse=True)

    results = [kb_item for _, kb_item in scored[: args.top_k]]

    logger.info(f"kb_search: query='{query}' hits={len(results)}")

    payload = KBSearchResult(
        query=query,
        results=results,
    )

    return ToolResult(tool_name="kb_search", success=True, data=payload.model_dump())
