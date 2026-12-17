"""The axSpA condition pack: its recognised ASAS/SPARTAN criteria, the intake
answer patterns that satisfy each one, and the imaging signal codes the hosted
LLM reads from a radiology report, all kept separate from the generic
ingestion, timeline and model code (AC-029, NFR-010). This PoC pack covers
only axSpA; a future condition pack is a new module like this one, not a
rebuild of the generic code (AC-030).

No tier thresholds are defined yet: the risk tier this pack will feed is not
computed anywhere in the PoC yet (it is a forward reference in the product
story), so there is nothing to configure here until that logic exists.
"""

# The recognised ASAS/SPARTAN criteria this rules engine evaluates (AC-017): every
# one of these always appears in a persona's case summary, each explicitly met or
# missing, so none is ever silently omitted.
INFLAMMATORY_BACK_PAIN_PATTERN = (
    "Inflammatory back pain pattern (morning stiffness, night pain, exercise response)"
)
NSAID_RESPONSE = "NSAID response"
FAMILY_HISTORY = "Family history"
ALTERNATING_BUTTOCK_PAIN = "Alternating buttock pain"
IMAGING_EVIDENCE = "Imaging evidence"
LABORATORY_EVIDENCE = "Laboratory evidence"

CRITERIA_NAMES: list[str] = [
    INFLAMMATORY_BACK_PAIN_PATTERN,
    NSAID_RESPONSE,
    FAMILY_HISTORY,
    ALTERNATING_BUTTOCK_PAIN,
    IMAGING_EVIDENCE,
    LABORATORY_EVIDENCE,
]


def qualifies_morning_stiffness(value: str) -> bool:
    """30 minutes or more of morning stiffness is the inflammatory-range answer
    (the "30 to 60 minutes" and "More than 60 minutes" options)."""
    return "60 minutes" in value.lower()


def qualifies_yes(value: str) -> bool:
    return value.strip().lower() == "yes"


def qualifies_nsaid_relief(value: str) -> bool:
    return "marked" in value.lower()


def qualifies_family_history(value: str) -> bool:
    """Any answer naming a relative or condition counts; "no" and "not sure" don't."""
    return value.strip().lower() not in {"", "no", "not sure"}


# The field a DiagnosticReport entry's radiology report text is read from, when it
# carries one.
RADIOLOGY_REPORT_TEXT_FIELD = "conclusion"

# The axSpA imaging signal codes the hosted LLM is asked to read out of one
# radiology report of the sacroiliac joints (AC-026).
IMAGING_SYSTEM_PROMPT = (
    "You read one radiology report of the sacroiliac joints for axial spondyloarthritis "
    "(axSpA). Reply with only a JSON object with these boolean keys: sacroiliitis, "
    "iliac_side_only_sclerosis, erosions_present, bone_marrow_edema."
)

IMAGING_FINDING_KEYS = (
    "sacroiliitis",
    "iliac_side_only_sclerosis",
    "erosions_present",
    "bone_marrow_edema",
)


def imaging_weighs_against_axspa(findings: dict[str, bool]) -> bool:
    """Iliac-side-only sclerosis with no erosions (AC-028's example) favors osteitis
    condensans ilii over axSpA, so it weighs against rather than for it.
    """
    return bool(findings.get("iliac_side_only_sclerosis")) and not findings.get("erosions_present")


# Record labels that may already sit in a patient's chart and can look like an
# alternative explanation for their symptoms (AC-041), each paired with a plain-language
# note on why it does not fully explain the enthesitis, NSAID-response and other
# inflammatory findings pointing toward axSpA. Matched case-insensitively against a
# Condition entry's text label.
CONFLICTING_LABEL_NOTES: dict[str, str] = {
    "fibromyalgia": (
        "A fibromyalgia label does not fully explain the enthesitis and marked NSAID "
        "response also recorded for this patient, which point toward axSpA."
    ),
    "anxiety": (
        "An anxiety label does not fully explain the inflammatory back pain pattern and "
        "NSAID response also recorded for this patient, which point toward axSpA."
    ),
}


def conflicting_label_note(label: str) -> str | None:
    """The plain-language note explaining why `label` may not fully explain the
    axSpA-pointing findings, or None when the label carries no known conflict
    (AC-041).
    """
    lowered = label.strip().lower()
    for keyword, note in CONFLICTING_LABEL_NOTES.items():
        if keyword in lowered:
            return note
    return None


def imaging_finding_description(findings: dict[str, bool]) -> str:
    """The plain description one interpreted report's findings are shown under. When the
    findings weigh against axSpA (AC-028), the alternative explanation -- osteitis
    condensans ilii -- is named explicitly rather than left for the reader to infer
    from the raw findings (AC-052).
    """
    parts = []
    if findings.get("sacroiliitis"):
        parts.append("sacroiliitis")
    if findings.get("iliac_side_only_sclerosis"):
        parts.append("iliac-side-only sclerosis")
    parts.append("erosions present" if findings.get("erosions_present") else "no erosions")
    if findings.get("bone_marrow_edema"):
        parts.append("bone marrow edema")
    description = ", ".join(parts)
    if imaging_weighs_against_axspa(findings):
        description += " (favors osteitis condensans ilii over sacroiliitis)"
    return description


# Lab test names the rules engine recognises as laboratory counter-evidence when
# their result reads as normal/negative (AC-055): a normal CRP or a negative
# HLA-B27 does not rule out axSpA by itself, but it weighs against it and is shown
# as such. A recorded NSAID response reading as no improvement is listed the same
# way, whether it comes from a chart entry or an intake answer.
_LAB_NORMAL_COUNTER_EVIDENCE: dict[str, tuple[str, ...]] = {
    "crp": ("normal", "within normal range", "negative"),
    "hla-b27": ("negative",),
    "hla b27": ("negative",),
    "nsaid": ("no noticeable improvement", "no relief", "no improvement"),
}


def lab_weighs_against_axspa(code_text: str, value_text: str) -> bool:
    """A lab result weighs against axSpA (AC-055) when it names a recognised lab
    (CRP, HLA-B27) and its value reads as normal or negative.
    """
    code = code_text.strip().lower()
    value = value_text.strip().lower()
    for lab_name, normal_values in _LAB_NORMAL_COUNTER_EVIDENCE.items():
        if lab_name in code and any(normal in value for normal in normal_values):
            return True
    return False


def lab_finding_description(code_text: str, value_text: str) -> str:
    """The plain description one lab counter-evidence item is shown under (AC-055)."""
    return f"{code_text.strip()}: {value_text.strip()}"


def qualifies_nsaid_non_response(value: str) -> bool:
    """A clearly negative NSAID response (no improvement at all) is listed as
    counter-evidence against axSpA (AC-055), distinct from simply not meeting the
    NSAID response criterion.
    """
    lowered = value.strip().lower()
    return "no noticeable improvement" in lowered or "no relief" in lowered


NSAID_NON_RESPONSE_DESCRIPTION = "No noticeable improvement with NSAIDs, which weighs against axSpA"


def condition_is_uveitis(label: str) -> bool:
    """True when `label` names uveitis, an extra-articular manifestation associated
    with axSpA (AC-053) that claims data alone would not surface.
    """
    return "uveitis" in label.strip().lower()


UVEITIS_EVIDENCE_DESCRIPTION = (
    "Uveitis recorded in your history, an extra-articular manifestation associated with axSpA"
)

UVEITIS_INTAKE_JOIN_NOTE = "which lines up with the family history of uveitis you told us about"
