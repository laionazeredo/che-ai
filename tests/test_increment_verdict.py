"""Contract tests for the verdict projection (F4).

The projection is where a manager learns the truth about an increment: which criteria are actually
verified, which are still waiting on an observed effect, and which are blocked. These tests hold the
two invariants that make that truth trustworthy — a green never appears without its evidence (A-1),
and one project's results never colour another project's verdict (A-2) — plus the isolation the
fifteen-increment case depends on.
"""

from __future__ import annotations

import json

import pytest

from che_core.cli import main
from che_core.diagnostics import CheError
from che_core.increment import project_verdict


def _increment(*criteria, project="che-ai"):
    return {
        "project": project,
        "beneficiary": "the release manager",
        "outcome": "a refund lands in the buyer's account within one minute",
        "risk": "medium",
        "limits": "one staff account, sandbox keys only",
        "criteria": list(criteria),
    }


def _criterion(criterion_id, mandatory=True):
    return {
        "id": criterion_id,
        "statement": f"{criterion_id} holds",
        "mandatory": mandatory,
        "method": "api",
        "environment": "local",
        "evidence": "api_response",
    }


def test_a_complete_result_set_projects_one_verdict_per_criterion():
    increment = _increment(_criterion("C-1"), _criterion("C-2"))
    results = {
        "C-1": {"status": "passed", "evidence": "api_response#200"},
        "C-2": {"status": "delivered", "evidence": "screenshot"},
    }

    result = project_verdict(increment, results)

    assert result["project"] == "che-ai"
    by_id = {item["id"]: item for item in result["criteria"]}
    assert by_id["C-1"]["verdict"] == "verified"
    assert by_id["C-2"]["verdict"] == "pending_observation"
    assert result["summary"] == {"verified": 1, "pending_observation": 1, "blocked": 0}


def test_a_criterion_with_no_result_is_blocked():
    increment = _increment(_criterion("C-1"), _criterion("C-2"))

    result = project_verdict(increment, {"C-1": {"status": "passed", "evidence": "api_response#200"}})

    by_id = {item["id"]: item for item in result["criteria"]}
    assert by_id["C-2"]["verdict"] == "blocked"
    assert by_id["C-2"]["reason"] == "no result recorded"


def test_a_verified_criterion_without_evidence_crashes():
    increment = _increment(_criterion("C-1"))

    with pytest.raises(CheError) as raised:
        project_verdict(increment, {"C-1": {"status": "passed"}})

    assert raised.value.code == "INCREMENT_VERIFIED_WITHOUT_EVIDENCE"
    assert "C-1" in raised.value.message


def test_a_result_tagged_with_another_project_crashes():
    increment = _increment(_criterion("C-1"))

    with pytest.raises(CheError) as raised:
        project_verdict(increment, {"C-1": {"status": "passed", "evidence": "x", "project": "other-co"}})

    assert raised.value.code == "INCREMENT_RESULT_OTHER_PROJECT"
    assert "other-co" in raised.value.message


def test_a_delivered_action_is_pending_observation_not_verified():
    increment = _increment(_criterion("C-1"))

    result = project_verdict(increment, {"C-1": {"status": "delivered", "evidence": "receipt"}})

    assert result["criteria"][0]["verdict"] == "pending_observation"


def test_fifteen_increments_across_two_projects_stay_isolated():
    counts = {}
    for index in range(15):
        project = "che-ai" if index % 2 == 0 else "other-co"
        increment = _increment(_criterion("C-1"), project=project)
        results = {"C-1": {"status": "passed", "evidence": f"run-{index}", "project": project}}

        result = project_verdict(increment, results)

        assert result["project"] == project
        assert result["criteria"][0]["verdict"] == "verified"
        assert result["criteria"][0]["evidence"] == f"run-{index}"
        counts[project] = counts.get(project, 0) + 1

    assert counts == {"che-ai": 8, "other-co": 7}


def test_the_cli_projects_the_verdict_as_json(capsys):
    increment = _increment(_criterion("C-1"))
    results = {"C-1": {"status": "passed", "evidence": "api_response#200"}}

    main(["increment", "verdict", json.dumps(increment), json.dumps(results), "--json"])

    echoed = json.loads(capsys.readouterr().out)
    assert echoed["ok"] is True
    assert echoed["summary"]["verified"] == 1
