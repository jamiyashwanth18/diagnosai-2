"""Seam for every call this app makes to the Anthropic (Claude) hosted LLM.

Everywhere else in the app, call these functions through this module
(`from app.integrations import anthropic`, then `anthropic.interpret_imaging(text)`),
never the `anthropic` package directly: that keeps the real network call in one
place, and lets tests fake it without importing the package.
"""

import json
import os

from app.conditions import axspa

ANTHROPIC_API_KEY_ENV = "ANTHROPIC_API_KEY"


def interpret_imaging(report_text: str) -> dict:
    """Ask the hosted LLM to read one radiology report's text for sacroiliitis and
    erosion detail (AC-026). Returns a plain dict keyed by
    app.conditions.axspa.IMAGING_FINDING_KEYS, each value a bool.
    """
    import anthropic

    client = anthropic.Anthropic(api_key=os.getenv(ANTHROPIC_API_KEY_ENV))
    message = client.messages.create(
        # claude-3-5-haiku-latest was retired (2026-02-19); claude-haiku-4-5 is the
        # current small/cheap model this call needs.
        model="claude-haiku-4-5-20251001",
        max_tokens=200,
        system=axspa.IMAGING_SYSTEM_PROMPT,
        messages=[{"role": "user", "content": report_text}],
    )
    raw = "".join(block.text for block in message.content if getattr(block, "type", None) == "text")
    parsed = json.loads(raw)
    return {key: bool(parsed.get(key)) for key in axspa.IMAGING_FINDING_KEYS}
