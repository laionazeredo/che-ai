"""The verifiable-increment contract — an increment that cannot be checked never starts.

WHY THIS EXISTS
---------------
An increment is a promise a manager authorises: a named outcome, for a named beneficiary, with the
proof that will show it happened. Left implicit, that promise decays into "we ran the command",
which is not the same as the criterion being met. ``validate`` reads the intake *before* execution
and refuses it while any mandatory criterion still lacks a method, an environment or its expected
evidence — the cheapest moment to notice a criterion nobody can check.

WHAT IT DELIBERATELY DOES NOT DO
--------------------------------
It runs nothing, scores nothing and decides no verdict. It normalises the intake and blocks the
unverifiable; execution, evidence reuse and the per-criterion verdict belong to later slices.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List

from che_core.diagnostics import fail

#: Identity and constraint fields every intake must carry (§3 PRE).
REQUIRED_INTAKE = ("project", "beneficiary", "outcome", "risk", "limits")
#: A mandatory criterion is only checkable when all three of these are named.
REQUIRED_PROOF = ("method", "environment", "evidence")
#: The keys a normalised criterion keeps; anything else is dropped from the echoed intake.
CRITERION_KEYS = ("id", "statement", "mandatory", "method", "environment", "evidence")


def _as_list(value: Any) -> List[str]:
    """Coerce ``None``/``str``/``list`` into a list of non-empty stripped strings."""
    if value is None:
        items: List[Any] = []
    elif isinstance(value, (list, tuple)):
        items = list(value)
    else:
        items = [value]
    return [text for text in (str(item).strip() for item in items) if text]


def normalise_increment(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Fill defaults and order the intake so the same intent always echoes the same shape.

    PRE: ``payload`` is a mapping.
    POST: returns a new dict; ``payload`` is not mutated. Criteria are ordered by id.
    """
    criteria: List[Dict[str, Any]] = []
    for raw in payload.get("criteria") or []:
        if not isinstance(raw, dict):
            continue
        criterion = {
            "id": str(raw.get("id") or "").strip(),
            "statement": str(raw.get("statement") or "").strip(),
            "mandatory": bool(raw.get("mandatory", False)),
        }
        for key in REQUIRED_PROOF:
            criterion[key] = str(raw.get(key) or "").strip()
        criteria.append(criterion)
    criteria.sort(key=lambda item: item["id"])

    return {
        "project": str(payload.get("project") or "").strip(),
        "beneficiary": str(payload.get("beneficiary") or "").strip(),
        "outcome": str(payload.get("outcome") or "").strip(),
        "exclusions": _as_list(payload.get("exclusions")),
        "risk": str(payload.get("risk") or "").strip(),
        "limits": str(payload.get("limits") or "").strip(),
        "criteria": criteria,
    }


def _incomplete_fields(increment: Dict[str, Any]) -> List[str]:
    """The required intake fields left blank, plus ``criteria`` when no criterion survives."""
    missing = [key for key in REQUIRED_INTAKE if not increment.get(key)]
    if not increment["criteria"]:
        missing.append("criteria")
    return missing


def _unverifiable_criteria(increment: Dict[str, Any]) -> List[str]:
    """One ``<id> (missing a, b)`` line per mandatory criterion whose proof is incomplete."""
    problems: List[str] = []
    for criterion in increment["criteria"]:
        if not criterion["mandatory"]:
            continue
        absent = [key for key in REQUIRED_PROOF if not criterion[key]]
        if absent:
            label = criterion["id"] or criterion["statement"] or "unnamed criterion"
            problems.append(f"{label} (missing {', '.join(absent)})")
    return problems


def validate_increment(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Normalise an intake and refuse it while any mandatory criterion is unverifiable.

    The proof gate is checked first: it is the reason this contract exists, so a payload that is
    both incompletely filled and unverifiable reports the criterion a person can actually act on.

    PRE: ``payload`` is the parsed intake mapping.
    POST: returns ``{"ok": True, "increment": <normalised>}``, or raises ``CheError``:
    ``INCREMENT_UNVERIFIABLE`` naming the criteria without proof, else ``INCREMENT_INCOMPLETE``
    naming the blank required fields.
    """
    increment = normalise_increment(payload)

    unverifiable = _unverifiable_criteria(increment)
    if unverifiable:
        fail("INCREMENT_UNVERIFIABLE", criteria="; ".join(unverifiable))

    incomplete = _incomplete_fields(increment)
    if incomplete:
        fail("INCREMENT_INCOMPLETE", fields=", ".join(incomplete))

    return {"ok": True, "increment": increment}


def parse_intake(payload_s: str) -> Dict[str, Any]:
    """Read the intake from its JSON string form, surfacing a typed error instead of a traceback.

    PRE: ``payload_s`` is the raw argument the caller passed.
    POST: returns a mapping, or raises ``INVALID_JSON`` when it is malformed or not an object.
    """
    try:
        payload = json.loads(payload_s)
    except json.JSONDecodeError as exc:
        fail("INVALID_JSON", path="<intake>", detail=str(exc))
    if not isinstance(payload, dict):
        fail("INVALID_JSON", path="<intake>", detail="the intake must be a JSON object")
    return payload
