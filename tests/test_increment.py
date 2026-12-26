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
from che_core.increment import normalise_increment, validate_increment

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
