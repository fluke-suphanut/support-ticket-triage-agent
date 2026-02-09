from __future__ import annotations

import re
from typing import Any, Dict, List, Tuple

from app.schemas.triage import Urgency, Sentiment


# Helpers


def detect_language(text: str) -> str:
    """
    Very lightweight language detection:
    - If Thai characters present -> th
    - Else -> en
    - If mixed -> mixed
    """
    has_thai = bool(re.search(r"[\u0E00-\u0E7F]", text))
    has_latin = bool(re.search(r"[A-Za-z]", text))
    if has_thai and has_latin:
        return "mixed"
    if has_thai:
        return "th"
    return "en"


def _contains_any(text: str, keywords: List[str]) -> bool:
    t = text.lower()
    return any(k in t for k in keywords)


def _count_any(text: str, keywords: List[str]) -> int:
    t = text.lower()
    return sum(1 for k in keywords if k in t)


# Rule-based classifiers


def infer_sentiment(text: str) -> Sentiment:
    t = text.lower()

    angry_markers = [
        "this is getting ridiculous",
        "hello??",
        "now.",
        "fixed now",
        "disputing",
        "bank",
        "ridiculous",
    ]
    frustrated_markers = [
        "still",
        "doesn't work",
        "cant",
        "can't",
        "cannot",
        "help",
        "urgent",
        "asap",
        "โวย",
        "ช่วยเช็ค",
        "เข้าไม่ได้",
    ]
    happy_markers = ["thanks", "thank you", "😊", "great", "nice"]

    if "???" in text or _contains_any(t, angry_markers):
        return Sentiment.angry
    if _contains_any(t, happy_markers):
        return Sentiment.happy
    if _contains_any(t, frustrated_markers) or "?" in text:
        return Sentiment.frustrated
    return Sentiment.neutral


def infer_issue_type_and_product(text: str) -> Tuple[str, str]:
    """
    Returns: (issue_type, product)
    """
    t = text.lower()

    # Infra
    if _contains_any(t, ["error 500", "500", "เข้าไม่ได้", "ระบบเข้าไม่ได้", "server error"]):
        if _contains_any(
            t, ["asia", "region", "status", "operational", "เอเชีย", "ภูมิภาค"]
        ):
            return "infra_region_outage_suspected", "Enterprise login/access"
        return "infra_login_error_500", "Login/Access"

    # Billing
    if _contains_any(
        t,
        [
            "payment failed",
            "upgrade",
            "pending charge",
            "pending charges",
            "charged",
            "charges",
            "refund",
            "dispute",
            "bank",
            "pro access",
            "29.99",
        ],
    ):
        if _contains_any(t, ["two", "three", "2", "3", "multiple"]) and _contains_any(
            t, ["charge", "charges", "pending"]
        ):
            return "billing_duplicate_charges", "Pro upgrade"
        if _contains_any(t, ["payment failed", "failed", "declined"]):
            return "billing_payment_failed", "Pro upgrade"
        if _contains_any(t, ["refund", "reversed", "reversal", "dispute"]):
            return "billing_refund_request", "Billing"
        return "billing_payment_failed", "Pro upgrade"

    # Dark mode
    if _contains_any(
        t, ["dark mode", "theme", "appearance", "system default", "toggle"]
    ):
        if _contains_any(
            t, ["bug", "still shows", "still light", "does not", "doesn't", "missing"]
        ):
            return "ui_dark_mode_bug", "Appearance/Theming"
        if _contains_any(
            t,
            [
                "schedule",
                "auto-switch",
                "6pm",
                "feature request",
                "would be cool",
                "added it",
            ],
        ):
            return "feature_request_dark_mode_schedule", "Appearance/Theming"
        return "general_product_question", "Appearance/Theming"

    return "general_product_question", "General"


def infer_urgency(text: str, customer_profile: Dict[str, Any] | None = None) -> Urgency:
    """
    Use message + customer profile (if present) to decide urgency.
    """
    t = text.lower()
    plan = (customer_profile or {}).get("plan", "").lower()
    seats = int((customer_profile or {}).get("seats", 1) or 1)
    flags = (customer_profile or {}).get("flags", {}) or {}

    # Critical signals
    critical_markers = [
        "fixed now",
        "now.",
        "in 2 hours",
        "end of day",
        "disputing",
        "dispute",
        "bank",
        "ธนาคาร",
        "chargeback",
        "can't access",
        "cant access",
        "cannot access",
        "system down",
        "เข้าไม่ได้",
        "ลูกค้าโวย",
        "deal",
        "demo",
        "major client",
        "วันนี้",
    ]
    if _contains_any(t, critical_markers) or "???" in text:
        if plan == "enterprise" or seats >= 20 or flags.get("vip") is True:
            return Urgency.critical
        if _contains_any(t, ["dispute", "bank", "chargeback", "disputing"]):
            return Urgency.critical
        return Urgency.high

    # High signals
    high_markers = [
        "urgent",
        "asap",
        "multiple charges",
        "three charges",
        "two pending",
        "still don't have",
        "still dont have",
        "still free plan",
    ]
    if _contains_any(t, high_markers):
        return Urgency.high

    # Medium signals
    if _contains_any(t, ["bug", "doesn't work", "does not work", "ผิดปกติ", "problem"]):
        return Urgency.medium

    # Otherwise low
    return Urgency.low


def rule_based_triage(
    message: str,
    customer_profile: Dict[str, Any] | None = None,
    conversation_messages: List[Dict[str, Any]] | None = None,
) -> Dict[str, Any]:
    """
    Produce triage dict compatible with TriageResult model_dump keys.
    """
    language = detect_language(message)
    sentiment = infer_sentiment(message)
    issue_type, product = infer_issue_type_and_product(message)
    urgency = infer_urgency(message, customer_profile=customer_profile)

    # Simple escalation
    if conversation_messages:
        joined = " ".join((m.get("text") or "") for m in conversation_messages[-4:])
        frustration_hits = _count_any(
            joined,
            ["still", "hello", "urgent", "dispute", "เข้าไม่ได้", "โวย", "deal", "demo"],
        )
        if frustration_hits >= 3 and urgency in (Urgency.medium, Urgency.high):
            urgency = Urgency.critical

    return {
        "urgency": urgency.value,
        "product": product,
        "issue_type": issue_type,
        "sentiment": sentiment.value,
        "language": language,
        "confidence": 0.65,
    }
