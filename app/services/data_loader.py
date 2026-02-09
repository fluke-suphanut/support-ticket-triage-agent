from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Tuple

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

# simple in-process cache
_CACHE: Dict[str, Any] = {}


def _read_json(path: str) -> Any:
    if not os.path.exists(path):
        raise FileNotFoundError(f"Mock data file not found: {path}")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _data_path(*parts: str) -> str:
    return os.path.join(settings.data_dir, *parts)


def clear_cache() -> None:
    """For tests or reload scenarios."""
    _CACHE.clear()


def load_customer_profiles(force_reload: bool = False) -> Dict[str, Dict[str, Any]]:
    """
    Loads: data/customers/customer_profiles.json
    Returns: dict keyed by customer_id
    """
    key = "customer_profiles"
    if not force_reload and key in _CACHE:
        return _CACHE[key]

    path = _data_path("customers", "customer_profiles.json")
    data = _read_json(path)

    if not isinstance(data, dict):
        raise ValueError(
            "customer_profiles.json must be a JSON object keyed by customer_id"
        )

    _CACHE[key] = data
    logger.info(f"Loaded customer profiles: {len(data)}")
    return data


def load_kb(
    force_reload: bool = False,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """
    Loads:
      - data/kb/faq.json
      - data/kb/docs.json
    Returns: (faq_list, docs_list)
    """
    key = "kb"
    if not force_reload and key in _CACHE:
        return _CACHE[key]

    faq_path = _data_path("kb", "faq.json")
    docs_path = _data_path("kb", "docs.json")

    faq = _read_json(faq_path)
    docs = _read_json(docs_path)

    if not isinstance(faq, list):
        raise ValueError("faq.json must be a JSON array")
    if not isinstance(docs, list):
        raise ValueError("docs.json must be a JSON array")

    _CACHE[key] = (faq, docs)
    logger.info(f"Loaded KB: faq={len(faq)} docs={len(docs)}")
    return faq, docs


def load_specialist_map(force_reload: bool = False) -> Dict[str, Dict[str, Any]]:
    """
    Loads: data/routing/specialist_map.json
    Returns: dict keyed by issue_type
    """
    key = "specialist_map"
    if not force_reload and key in _CACHE:
        return _CACHE[key]

    path = _data_path("routing", "specialist_map.json")
    data = _read_json(path)

    if not isinstance(data, dict):
        raise ValueError(
            "specialist_map.json must be a JSON object keyed by issue_type"
        )

    _CACHE[key] = data
    logger.info(f"Loaded specialist map: {len(data)}")
    return data


def load_sample_tickets(force_reload: bool = False) -> List[Dict[str, Any]]:
    """
    Loads: data/tickets/sample_tickets.json
    Returns: list of tickets
    """
    key = "sample_tickets"
    if not force_reload and key in _CACHE:
        return _CACHE[key]

    path = _data_path("tickets", "sample_tickets.json")
    data = _read_json(path)

    if not isinstance(data, list):
        raise ValueError("sample_tickets.json must be a JSON array")

    _CACHE[key] = data
    logger.info(f"Loaded sample tickets: {len(data)}")
    return data


def get_customer_profile(customer_id: str) -> Dict[str, Any] | None:
    """
    Convenience helper used by tools.
    """
    profiles = load_customer_profiles()
    return profiles.get(customer_id)
