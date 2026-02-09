from __future__ import annotations

import json
import re
from typing import Any, Dict, Optional

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

try:
    from openai import OpenAI
except Exception:
    OpenAI = None


def _extract_json_object(text: str) -> Dict[str, Any]:
    """
    Best-effort JSON extraction:
    - If text is valid JSON -> parse
    - Else try to find the first {...} block and parse it
    """
    text = (text or "").strip()

    # Direct parse
    try:
        return json.loads(text)
    except Exception:
        pass

    # Find first JSON object block
    m = re.search(r"\{[\s\S]*\}", text)
    if not m:
        raise ValueError("LLM output did not contain a JSON object")

    return json.loads(m.group(0))


class LLMClient:
    """
    Minimal OpenAI chat wrapper.
    Designed for the homework: produce structured JSON from SYSTEM_PROMPT rules.
    """

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        self.api_key = api_key or settings.openai_api_key
        self.model = model or settings.openai_model

        if not self.api_key:
            raise RuntimeError("OPENAI_API_KEY is not set. Use rule-based fallback.")

        if OpenAI is None:
            raise RuntimeError(
                "openai package is not available. Did you install requirements?"
            )

        self._client = OpenAI(api_key=self.api_key)

    def chat_json(
        self,
        system_prompt: str,
        user_message: str,
        temperature: float = 0.2,
    ) -> Dict[str, Any]:
        """
        Ask the model to produce a single JSON object (as described in system_prompt).
        Returns parsed dict.
        """
        logger.info(f"LLM request model={self.model}")

        resp = self._client.chat.completions.create(
            model=self.model,
            temperature=temperature,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
        )

        content = resp.choices[0].message.content or ""
        parsed = _extract_json_object(content)
        return parsed
