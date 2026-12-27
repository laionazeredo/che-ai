"""Contract tests for the verifiable-increment intake (F0).

The intake is the moment a manager's promise meets the machine: a named outcome, a named
beneficiary and, per mandatory criterion, the method, environment and evidence that will show it
happened. These tests hold the two halves that make the contract worth having — an increment whose
mandatory proof is missing is refused before it runs, and a complete one echoes back a normalised,
stable intake.
"""

from __future__ import annotations

import json

import pytest

from che_core.cli import main
from che_core.diagnostics import CheError
from che_core.increment import (
    collect_sources,
    evaluate_equivalence,
    normalise_increment,
    validate_increment,
)

COMPLETE = {
    "project": "che-ai",
    "beneficiary": "the release manager",
    "outcome": "a refund lands in the buyer's account within one minute",
    "exclusions": ["chargebacks", "partial refunds"],
    "risk": "medium",
    "limits": "one staff account, sandbox keys only",
    "criteria": [
        {
            "id": "C-2",
            "statement": "the buyer sees the refund in the statement",
            "mandatory": True,
            "method": "browser",
            "environment": "preview",
            "evidence": "screenshot",
        },
        {
            "id": "C-1",
            "statement": "the API returns 200 with the refund id",
            "mandatory": True,
            "method": "api",
            "environment": "local",
            "evidence": "api_response",
        },
    ],
}


def _payload(**overrides):
    payload = json.loads(json.dumps(COMPLETE))
    payload.update(overrides)
    return payload


# ---------------------------------------------------------------------------------------------
# validate_increment — the refuse-or-echo contract
# ---------------------------------------------------------------------------------------------


def test_a_mandatory_criterion_without_proof_is_refused_and_named():
    payload = _payload()
    del payload["criteria"][0]["method"]
    del payload["criteria"][0]["environment"]

    with pytest.raises(CheError) as raised:
        validate_increment(payload)

    assert raised.value.code == "INCREMENT_UNVERIFIABLE"
    assert "C-2" in raised.value.message
    assert "method" in raised.value.message and "environment" in raised.value.message


def test_a_complete_increment_validates_and_echoes_a_normalised_intake():
    result = validate_increment(_payload())

    assert result["ok"] is True
    increment = result["increment"]
    assert increment["project"] == "che-ai"
    assert [c["id"] for c in increment["criteria"]] == ["C-1", "C-2"], "criteria are ordered by id"
    assert increment["exclusions"] == ["chargebacks", "partial refunds"]


def test_a_blank_required_field_is_refused():
    payload = _payload()
    payload["outcome"] = "   "
    payload["risk"] = ""

    with pytest.raises(CheError) as raised:
        validate_increment(payload)

    assert raised.value.code == "INCREMENT_INCOMPLETE"
    assert "outcome" in raised.value.message and "risk" in raised.value.message


def test_a_non_mandatory_criterion_may_skip_its_proof():
    payload = _payload()
    payload["criteria"].append({"id": "C-3", "statement": "a nice-to-have", "mandatory": False})

    result = validate_increment(payload)

    assert result["ok"] is True
    assert [c["id"] for c in result["increment"]["criteria"]] == ["C-1", "C-2", "C-3"]


def test_normalise_does_not_mutate_its_input():
    payload = _payload()

    normalise_increment(payload)

    assert "exclusions" in payload and payload["project"] == "che-ai"


# ---------------------------------------------------------------------------------------------
# The CLI surface — the same contract reachable from a terminal
# ---------------------------------------------------------------------------------------------


def test_the_cli_refuses_an_unverifiable_increment(capsys):
    payload = _payload()
    del payload["criteria"][1]["evidence"]

    with pytest.raises(SystemExit) as exited:
        main(["increment", "validate", json.dumps(payload)])

    assert exited.value.code == 2
    captured = capsys.readouterr()
    assert "C-1" in captured.err
    assert captured.out == "", "human mode writes the failure to stderr"


def test_the_cli_echoes_the_normalised_intake_as_json(capsys):
    main(["increment", "validate", json.dumps(_payload()), "--json"])

    captured = capsys.readouterr()
    echoed = json.loads(captured.out)
    assert echoed["ok"] is True
    assert echoed["increment"]["beneficiary"] == "the release manager"
    assert [c["id"] for c in echoed["increment"]["criteria"]] == ["C-1", "C-2"]


def test_the_cli_rejects_a_payload_that_is_not_json(capsys):
    with pytest.raises(SystemExit) as exited:
        main(["increment", "validate", "{not json"])

    assert exited.value.code == 2
    assert "is not valid JSON" in capsys.readouterr().err


# ---------------------------------------------------------------------------------------------
# collect_sources — several inputs, one contract, provenance intact (F1)
# ---------------------------------------------------------------------------------------------

TICKET = {
    "provider": "linear",
    "version": "ENG-42",
    "authority": "primary",
    "criteria": [
        {"id": "C-2", "statement": "the buyer sees the refund in the statement", "mandatory": True},
        {"id": "C-1", "statement": "the API returns 200 with the refund id", "mandatory": True},
    ],
}
BRIEF = {
    "provider": "brief.md",
    "version": "v3",
    "authority": "secondary",
    "criteria": [
        {"id": "C-1", "statement": "the API returns 200 with the refund id", "mandatory": True},
        {"id": "C-9", "statement": "the brief asks for an audit log", "mandatory": False},
    ],
}


def _sources(*sources):
    return {"sources": [json.loads(json.dumps(source)) for source in sources]}


def test_two_sources_fold_equivalent_requirements_into_one_contract():
    result = collect_sources(_sources(TICKET, BRIEF))

    assert result["ok"] is True
    assert [c["id"] for c in result["contract"]] == ["C-1", "C-2", "C-9"], "one row per id, ordered"
    assert not result["conflicts"], "same statement for C-1 is not a conflict"


def test_every_criterion_keeps_its_provider_version_and_authority():
    result = collect_sources(_sources(TICKET, BRIEF))

    by_id = {c["id"]: c for c in result["contract"]}
    assert (by_id["C-1"]["provider"], by_id["C-1"]["version"], by_id["C-1"]["authority"]) == (
        "linear",
        "ENG-42",
        "primary",
    ), "the highest-authority source wins a shared id"
    assert (by_id["C-9"]["provider"], by_id["C-9"]["authority"]) == ("brief.md", "secondary")


def test_the_contract_is_the_same_whichever_order_the_sources_arrive_in():
    forward = collect_sources(_sources(TICKET, BRIEF))
    backward = collect_sources(_sources(BRIEF, TICKET))

    assert forward["contract"] == backward["contract"]


def test_a_conflicting_statement_is_listed_with_both_providers():
    diverging = json.loads(json.dumps(BRIEF))
    diverging["criteria"][0]["statement"] = "the API returns 201 with a location header"

    result = collect_sources(_sources(TICKET, diverging))

    assert [c["id"] for c in result["conflicts"]] == ["C-1"]
    providers = {source["provider"] for source in result["conflicts"][0]["sources"]}
    assert providers == {"linear", "brief.md"}
    assert result["contract"][0]["provider"] == "linear", "the primary source still wins"


def test_a_denied_source_is_excluded_and_never_filled_from_elsewhere():
    denied = json.loads(json.dumps(BRIEF))
    denied["status"] = "denied"
    denied["reason"] = "product withdrew the audit requirement"

    result = collect_sources(_sources(TICKET, denied))

    assert [c["id"] for c in result["contract"]] == ["C-1", "C-2"], "C-9 from the denied source must not appear"
    assert [(e["provider"], e["version"], e["reason"]) for e in result["excluded"]] == [
        ("brief.md", "v3", "product withdrew the audit requirement")
    ]


def test_collect_sources_refuses_an_empty_source_list():
    with pytest.raises(CheError) as raised:
        collect_sources({"sources": []})

    assert raised.value.code == "INCREMENT_NO_SOURCES"


def test_collect_sources_refuses_a_list_with_no_mapping():
    with pytest.raises(CheError) as raised:
        collect_sources({"sources": ["linear", 42]})

    assert raised.value.code == "INCREMENT_NO_SOURCES"


def test_the_cli_folds_sources_into_a_contract_as_json(capsys):
    main(["increment", "sources", json.dumps(_sources(TICKET, BRIEF)), "--json"])

    echoed = json.loads(capsys.readouterr().out)
    assert echoed["ok"] is True
    assert [c["id"] for c in echoed["contract"]] == ["C-1", "C-2", "C-9"]


# ---------------------------------------------------------------------------------------------
# evaluate_equivalence — reuse only on an unchanged evidence context (F3)
# ---------------------------------------------------------------------------------------------

CONTEXT = {
    "criterion": "C-1",
    "revision": "9f2c1ab",
    "environment": "preview",
    "policy": "read-only",
    "coverage": "refund path",
}


def _context(**overrides):
    context = dict(CONTEXT)
    context.update(overrides)
    return context


def test_an_unchanged_context_reuses_the_prior_control():
    result = evaluate_equivalence(_context(), _context())

    assert result["verdict"] == "reuse"
    assert result["changed"] == []


def test_a_revision_change_escalates_and_names_the_field():
    result = evaluate_equivalence(_context(), _context(revision="0bead42"))

    assert result["verdict"] == "escalate"
    assert result["changed"] == ["revision"]


def test_a_changed_policy_always_escalates():
    result = evaluate_equivalence(_context(), _context(policy="read-write"))

    assert result["verdict"] == "escalate"
    assert result["changed"] == ["policy"]


def test_several_changes_are_listed_in_canonical_order():
    result = evaluate_equivalence(_context(), _context(environment="staging", coverage="refund and chargeback"))

    assert result["changed"] == ["environment", "coverage"], "differs from EQUIVALENCE_FIELDS order"


def test_a_change_in_one_dimension_does_not_reuse_a_matching_one():
    prior = _context(criterion="C-2", revision="aaa")
    current = _context(criterion="C-2", revision="bbb")

    assert evaluate_equivalence(prior, current)["changed"] == ["revision"]


def test_the_cli_reports_the_changed_fields_as_json(capsys):
    main(["increment", "equivalence", json.dumps(_context()), json.dumps(_context(policy="read-write")), "--json"])

    echoed = json.loads(capsys.readouterr().out)
    assert echoed["verdict"] == "escalate"
    assert echoed["changed"] == ["policy"]
