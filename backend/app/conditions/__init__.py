"""Condition-specific configuration packages (NFR-010).

Each condition this app supports gets its own module here: the criteria it
evaluates, the signal codes/keywords it looks for in a persona's timeline, and any
tier thresholds it defines. These stay separate from the generic ingestion, timeline
and scoring code in app/services.py, so adding a future condition pack is a
configuration job rather than a rebuild (AC-029).

The PoC implements only axSpA (app/conditions/axspa.py). Consistent with that
decision, no generic multi-condition registry, base class or framework lives here:
just the one condition's configuration (AC-030).
"""
