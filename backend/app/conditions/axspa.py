"""The axSpA condition configuration (AC-029, NFR-010): the ASAS/SPARTAN criteria this
PoC evaluates, the signal keywords each one looks for in a timeline entry's
description, the age threshold its first criterion enforces, and the tier threshold
the combined risk tier is read off.

Kept separate from the generic ingestion, timeline and rules-engine code in
app/services.py: that code only calls the plain functions and reads the plain data
below, never axSpA-specific knowledge directly. A future condition pack is added by
writing a sibling module like this one and pointing the generic code at it; no
multi-condition framework is required for this PoC, which ships axSpA alone (AC-030).
"""

from datetime import date, datetime

from app.schemas import RiskTier

# The age limit (years) below which back pain's onset still counts toward the first
# ASAS/SPARTAN criterion.
AGE_LIMIT_YEARS = 45

# The full set of ASAS/SPARTAN criteria this condition pack evaluates, in a fixed
# order, so a persona's case summary always lists all of them, each either met or
# missing (AC-016, AC-017 of this pack's rules-engine story). Each label names every
# signal that criterion's detector accepts, so a maintainer or a caller reading the
# case summary can see exactly which axSpA-specific evidence it is built from.
CRITERIA_DEFINITIONS: list[tuple[str, str]] = [
    (
        "back_pain_before_45_with_asas_flag",
        "Chronic back pain starting before age 45, with an ASAS flag "
        "(HLA-B27 positive, a marked NSAID response, or a family history of axSpA, "
        "uveitis, psoriasis or IBD)",
    ),
    (
        "sacroiliitis_on_imaging_with_spa_feature",
        "Sacroiliitis on imaging, plus at least one SpA feature",
    ),
]

# Timeline entry description keywords (case-insensitive) a criterion looks for. One
# detector works for a Condition, an Observation, a DiagnosticReport finding or a "You
# told us" intake answer alike, since every timeline entry already carries a plain
# description.
BACK_PAIN_KEYWORDS = ("back pain",)
ASAS_FLAG_KEYWORDS = ("psoriasis", "uveitis", "inflammatory bowel disease")
SACROILIITIS_KEYWORDS = ("sacroiliitis",)
SPA_FEATURE_KEYWORDS = ("marked relief", "some relief")


def mentions_any(description: str, keywords: tuple[str, ...]) -> bool:
    """Whether a timeline entry's description mentions any of the given keywords."""
    lowered = description.lower()
    return any(keyword in lowered for keyword in keywords)


def is_asas_flag(description: str) -> bool:
    """HLA-B27 only counts as an ASAS flag when it is reported positive; the other
    flags are reported as findings in themselves.
    """
    lowered = description.lower()
    if "hla-b27" in lowered:
        return "positive" in lowered
    return mentions_any(description, ASAS_FLAG_KEYWORDS)


def age_at(birth_date: date, at: datetime) -> int:
    """The age, in whole years, a person born on birth_date had at the given moment."""
    age = at.year - birth_date.year
    if (at.month, at.day) < (birth_date.month, birth_date.day):
        age -= 1
    return age


# The tier threshold (AC-029, NFR-010): the minimum number of this condition pack's
# ASAS/SPARTAN criteria that must be met before the combined risk tier reaches High;
# with none met there is not enough rules-engine evidence to clear Insufficient
# history on this signal alone.
HIGH_TIER_MET_THRESHOLD = 1


def tier_for_met_count(met_count: int) -> RiskTier:
    """The combined axSpA risk tier for how many of this condition's criteria are met."""
    if met_count >= HIGH_TIER_MET_THRESHOLD:
        return RiskTier.HIGH
    return RiskTier.INSUFFICIENT_HISTORY
