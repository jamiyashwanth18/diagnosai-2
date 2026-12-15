"""Hosted-LLM radiology report interpretation (US-012).

Reads a persona's synthetic radiology report text and extracts the sacroiliitis and
erosion imaging detail that weighs for or against axSpA (AC-026): sclerosis pattern
(for example iliac-side-only vs bilateral), presence or absence of erosions, and bone
marrow edema. When no hosted LLM API key is configured, `is_configured()` is False and
callers must not call `interpret_report_text` at all (AC-027): the missing
interpretation is reported instead of silently treated as negative.
"""

import json
import os
from dataclasses import dataclass

import anthropic

# The model this story was approved against (docs/sdlc/requirements/README.md): "AI
# provider: Anthropic (Claude) ... env ANTHROPIC_API_KEY". Kept as the current,
# undated alias (rather than a dated snapshot) so it keeps resolving as Anthropic
# retires older snapshots.
MODEL = "claude-haiku-4-5"

_API_KEY_VAR = "ANTHROPIC_API_KEY"

_PROMPT = """You are reading a synthetic radiology report of the sacroiliac joints for \
signs of axial spondyloarthritis (axSpA). Read the report text below and reply with a \
single JSON object and nothing else, with exactly these keys:

- "sclerosis_pattern": one of "iliac_side_only", "bilateral", "none", "unclear"
- "erosions_present": true or false
- "bone_marrow_edema": true or false
- "weighs_against_axspa": true when the pattern (for example iliac-side-only sclerosis \
with no erosions) points away from axSpA and toward a look-alike condition, false \
otherwise
- "summary": a short plain-language sentence describing the finding

Report text:
{report_text}
"""


@dataclass
class ImagingInterpretation:
    """One hosted-LLM interpretation of a radiology report's imaging findings (AC-026)."""

    sclerosis_pattern: str | None
    erosions_present: bool | None
    bone_marrow_edema: bool | None
    weighs_against_axspa: bool
    summary: str


def is_configured() -> bool:
    """Whether a hosted LLM API key is configured (AC-026 vs AC-027)."""
    return bool(os.getenv(_API_KEY_VAR))


def _client() -> anthropic.Anthropic:
    return anthropic.Anthropic(api_key=os.environ[_API_KEY_VAR])


def _parse_interpretation(text: str) -> ImagingInterpretation:
    """The model's JSON reply, parsed into an ImagingInterpretation. Tolerates a reply
    that wraps the JSON object in other text by taking the first `{...}` span.
    """
    start = text.index("{")
    end = text.rindex("}") + 1
    data = json.loads(text[start:end])
    return ImagingInterpretation(
        sclerosis_pattern=data.get("sclerosis_pattern"),
        erosions_present=data.get("erosions_present"),
        bone_marrow_edema=data.get("bone_marrow_edema"),
        weighs_against_axspa=bool(data.get("weighs_against_axspa", False)),
        summary=str(data.get("summary", "")),
    )


def interpret_report_text(report_text: str) -> ImagingInterpretation:
    """Call the hosted LLM to extract sacroiliitis/erosion imaging findings out of this
    radiology report text (AC-026). Only called when `is_configured()` is True.
    """
    response = _client().messages.create(
        model=MODEL,
        max_tokens=512,
        messages=[{"role": "user", "content": _PROMPT.format(report_text=report_text)}],
    )
    text = "".join(block.text for block in response.content if hasattr(block, "text"))
    return _parse_interpretation(text)
