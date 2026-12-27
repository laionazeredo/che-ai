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
#: A source a denied status settles: its requirements are excluded, never filled from elsewhere.
DENIED_STATUS = "denied"
#: Lower rank wins a conflict; unknown authorities sink below the known two.
AUTHORITY_RANK = {"primary": 0, "secondary": 1}
#: The evidence dimensions a prior control and the current one must share before a verdict is reused.
EQUIVALENCE_FIELDS = ("criterion", "revision", "environment", "policy", "coverage")
#: A result may only report these three verdicts; anything else is treated as blocked, never green.
VERDICTS = ("verified", "pending_observation", "blocked")
#: Result statuses that claim the criterion is met — a claim that must carry its evidence.
VERIFIED_STATUSES = ("verified", "passed", "pass")
#: Result statuses where the action happened but its effect is still to be observed.
PENDING_STATUSES = ("pending", "pending_observation", "delivered", "observed_later")


def _as_list(value: Any) -> List[str]:
    """Coerce ``None``/``str``/``list`` into a list of non-empty stripped strings."""
    if value is None:
        items: List[Any] = []
    elif isinstance(value, (list, tuple)):
        items = list(value)
    else:
        items = [value]
    return [text for text in (str(item).strip() for item in items) if text]


def _normalise_criteria(raw_items: Any) -> List[Dict[str, Any]]:
    """One shape for every criterion, ordered by id so the same input always echoes the same list."""
    criteria: List[Dict[str, Any]] = []
    for raw in raw_items or []:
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
    return criteria


def normalise_increment(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Fill defaults and order the intake so the same intent always echoes the same shape.

    PRE: ``payload`` is a mapping.
    POST: returns a new dict; ``payload`` is not mutated. Criteria are ordered by id.
    """
    return {
        "project": str(payload.get("project") or "").strip(),
        "beneficiary": str(payload.get("beneficiary") or "").strip(),
        "outcome": str(payload.get("outcome") or "").strip(),
        "exclusions": _as_list(payload.get("exclusions")),
        "risk": str(payload.get("risk") or "").strip(),
        "limits": str(payload.get("limits") or "").strip(),
        "criteria": _normalise_criteria(payload.get("criteria")),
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


# --- Scoped sources ----------------------------------------------------------


def _normalise_source(raw: Dict[str, Any]) -> Dict[str, Any]:
    """One source with its provenance intact; a missing status is treated as accepted."""
    return {
        "provider": str(raw.get("provider") or "").strip(),
        "version": str(raw.get("version") or "").strip(),
        "authority": str(raw.get("authority") or "").strip(),
        "status": str(raw.get("status") or "accepted").strip().lower(),
        "reason": str(raw.get("reason") or "").strip(),
        "criteria": _normalise_criteria(raw.get("criteria")),
    }


def _source_rank(source: Dict[str, Any]) -> tuple:
    """A total order over sources: known authority first, then provider, then version."""
    return (AUTHORITY_RANK.get(source["authority"], 99), source["provider"], source["version"])


def collect_sources(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Normalise several inputs into one acceptance contract, keeping provenance and conflicts.

    A denied source is excluded and contributes nothing: its requirements are never filled in from
    another provider (AB-2). Equivalent requirements — same id and statement — collapse to one
    criterion regardless of the order the sources arrive in.

    PRE: ``payload`` carries a non-empty ``sources`` list of mappings.
    POST: returns ``{"contract", "conflicts", "excluded"}``; deterministic for a given input set.
    """
    raw_sources = payload.get("sources")
    if not isinstance(raw_sources, list) or not raw_sources:
        fail("INCREMENT_NO_SOURCES")

    sources = [_normalise_source(source) for source in raw_sources if isinstance(source, dict)]
    if not sources:
        fail("INCREMENT_NO_SOURCES")
    excluded = [
        {
            "provider": source["provider"],
            "version": source["version"],
            "authority": source["authority"],
            "reason": source["reason"] or "denied",
        }
        for source in sources
        if source["status"] == DENIED_STATUS
    ]
    accepted = [source for source in sources if source["status"] != DENIED_STATUS]

    claims: Dict[str, List[tuple]] = {}
    for source in accepted:
        for criterion in source["criteria"]:
            claims.setdefault(criterion["id"], []).append((source, criterion))

    contract: List[Dict[str, Any]] = []
    conflicts: List[Dict[str, Any]] = []
    for criterion_id in sorted(claims):
        pairs = sorted(claims[criterion_id], key=lambda pair: _source_rank(pair[0]))
        winner_source, winner = pairs[0]
        contract.append(
            {
                **winner,
                "provider": winner_source["provider"],
                "version": winner_source["version"],
                "authority": winner_source["authority"],
            }
        )
        if len({criterion["statement"] for _, criterion in pairs}) > 1:
            conflicts.append(
                {
                    "id": criterion_id,
                    "sources": [
                        {"provider": source["provider"], "statement": criterion["statement"]}
                        for source, criterion in pairs
                    ],
                }
            )

    return {"ok": True, "contract": contract, "conflicts": conflicts, "excluded": excluded}


# --- Evidence equivalence ----------------------------------------------------


def _equivalence_context(payload: Dict[str, Any]) -> Dict[str, str]:
    """The five evidence dimensions, trimmed; an absent dimension is the empty string."""
    return {field: str(payload.get(field) or "").strip() for field in EQUIVALENCE_FIELDS}


def evaluate_equivalence(prior: Dict[str, Any], current: Dict[str, Any]) -> Dict[str, Any]:
    """Reuse a prior control only while every evidence dimension still matches.

    A verdict carries authority over the context that produced it. Once the criterion, revision,
    environment, policy or coverage moves, that authority is void: the change is named so the reviewer
    escalates rather than trust a green that no longer applies (AB-3). A changed policy always
    escalates because it alters what the check was permitted to do.

    PRE: ``prior`` and ``current`` are two evidence contexts.
    POST: returns ``{"ok": True, "verdict": "reuse", "changed": []}`` on an exact match, else
    ``{"ok": True, "verdict": "escalate", "changed": [<differing fields in canonical order>]}``.
    """
    before = _equivalence_context(prior)
    after = _equivalence_context(current)
    changed = [field for field in EQUIVALENCE_FIELDS if before[field] != after[field]]
    return {"ok": True, "verdict": "escalate" if changed else "reuse", "changed": changed}


# --- Verdict projection ------------------------------------------------------


def _normalise_results(payload: Any) -> Dict[str, Any]:
    """Accept results keyed by criterion id, or wrapped in ``{"results": {...}}``; else empty."""
    raw = payload.get("results") if isinstance(payload, dict) and "results" in payload else payload
    return raw if isinstance(raw, dict) else {}


def _project_criterion(criterion: Dict[str, Any], raw: Any) -> Dict[str, Any]:
    """Turn one recorded result into a verdict, refusing a green that carries no evidence (A-1)."""
    criterion_id = criterion["id"]
    if not isinstance(raw, dict):
        return {"id": criterion_id, "verdict": "blocked", "reason": "no result recorded"}

    status = str(raw.get("status") or "").strip().lower()
    evidence = str(raw.get("evidence") or "").strip()
    if status in VERIFIED_STATUSES:
        if not evidence:
            fail("INCREMENT_VERIFIED_WITHOUT_EVIDENCE", criterion=criterion_id)
        return {"id": criterion_id, "verdict": "verified", "evidence": evidence}
    if status in PENDING_STATUSES:
        return {"id": criterion_id, "verdict": "pending_observation", "evidence": evidence}
    return {
        "id": criterion_id,
        "verdict": "blocked",
        "reason": str(raw.get("reason") or status or "no result recorded"),
    }


def project_verdict(increment_payload: Dict[str, Any], results_payload: Any) -> Dict[str, Any]:
    """Project one verdict per criterion and keep the projection scoped to its project.

    Delivery is not effect: a result may only be ``verified`` when it carries its evidence, may be
    ``pending_observation`` while the effect is still to be seen, and is ``blocked`` otherwise. A
    result tagged with another project is impossible inside a project's own projection (A-2) and a
    verified criterion without evidence is impossible (A-1); both crash rather than mislead.

    PRE: ``increment_payload`` is a verifiable intake; ``results_payload`` is the recorded results,
    either keyed by criterion id or wrapped in ``{"results": {...}}``.
    POST: returns ``{"ok", "project", "criteria": [{id, verdict, ...}], "summary": {verdict: n}}``.
    """
    increment = validate_increment(increment_payload)["increment"]
    project = increment["project"]
    results = _normalise_results(results_payload)

    for criterion_id, raw in results.items():
        if isinstance(raw, dict):
            owner = str(raw.get("project") or "").strip()
            if owner and owner != project:
                fail("INCREMENT_RESULT_OTHER_PROJECT", criterion=str(criterion_id), project=owner, expected=project)

    criteria = [_project_criterion(criterion, results.get(criterion["id"])) for criterion in increment["criteria"]]
    summary = {verdict: sum(1 for item in criteria if item["verdict"] == verdict) for verdict in VERDICTS}
    return {"ok": True, "project": project, "criteria": criteria, "summary": summary}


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
