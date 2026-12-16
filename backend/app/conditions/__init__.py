"""Condition packs: each supported condition's criteria, signal codes and tier
thresholds live in their own module here, separate from the generic ingestion,
timeline and model code (NFR-010, AC-029). The PoC ships only the axSpA pack
(app.conditions.axspa); no generic multi-condition framework (a registry, a
condition-selection parameter, a base "condition pack" class) is needed for a
single condition to work this way (AC-030).
"""
