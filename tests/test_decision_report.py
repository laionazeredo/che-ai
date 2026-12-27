"""Contract tests for binding a manager decision to a durable report revision (F2).

A decision is only resumable if the thing it was based on can be reopened. These tests hold that
closed: the row carries the recommendation, the alternatives and the trade-offs, and it cites the
report by content hash — so a later session recovers the exact revision without the transcript. A
report from another project (or the repository) is refused, because the decision log is
project-scoped.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from che_core.cli import main
from che_core.decisions import bind_report_reference, filter_decisions
from che_core.diagnostics import CheError


def _report(paths, name: str = "brief.md") -> Path:
    """Write an operational report where Che stores them, inside the worktree's storage."""
    target = Path(paths["CHE_WORKSPACE_SHARED"]) / "reports" / name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("# Brief\n\nRecommendation: ship behind a flag.\n", encoding="utf-8")
    return target


# ---------------------------------------------------------------------------------------------
# The decision carries the brief and its revision
# ---------------------------------------------------------------------------------------------


def test_a_decision_records_recommendation_alternatives_and_the_report_revision(bound_worktree):
    repo, paths = bound_worktree
    report = _report(paths)
    payload = json.dumps(
        {
            "recommendation": "ship behind a flag",
            "alternatives": ["wait for the next cycle"],
            "trade_offs": {"delivery": "one day", "risk": "low"},
        }
    )

    main(["decision_append", str(repo), "DECISION", payload, "--report", str(report)])

    entries = filter_decisions(str(repo))
    assert len(entries) == 1
    data = entries[0]["data"]
    assert data["recommendation"] == "ship behind a flag"
    assert data["alternatives"] == ["wait for the next cycle"]
    assert data["trade_offs"] == {"delivery": "one day", "risk": "low"}
    assert data["report"]["sha256"] == hashlib.sha256(report.read_bytes()).hexdigest()


def test_the_history_reads_back_without_the_transcript(bound_worktree, capsys):
    repo, paths = bound_worktree
    report = _report(paths)
    main(["decision_append", str(repo), "DECISION", json.dumps({"recommendation": "ship"}), "--report", str(report)])
    capsys.readouterr()

    main(["decisions", "filter", str(repo), "--event", "decision", "--json"])

    out = json.loads(capsys.readouterr().out)
    assert out["count"] == 1
    record = out["decisions"][0]
    assert record["event"] == "DECISION"
    assert record["data"]["recommendation"] == "ship"
    assert record["data"]["report"]["sha256"], "the cited revision survives the round trip"


def test_binding_a_report_does_not_drop_the_callers_other_fields(bound_worktree):
    repo, paths = bound_worktree
    report = _report(paths)

    bound = bind_report_reference(str(repo), json.dumps({"recommendation": "ship", "owner": "release"}), str(report))

    data = json.loads(bound)
    assert data["owner"] == "release"
    assert data["report"]["bytes"] == report.stat().st_size


# ---------------------------------------------------------------------------------------------
# The boundary: a report from another project is refused (A-2, CRASH)
# ---------------------------------------------------------------------------------------------


def test_a_report_outside_the_bound_project_is_refused(bound_worktree, tmp_path):
    repo, _paths = bound_worktree
    outside = tmp_path / "another-project.md"
    outside.write_text("a report from somewhere else", encoding="utf-8")

    with pytest.raises(CheError) as raised:
        bind_report_reference(str(repo), "{}", str(outside))

    assert raised.value.code == "DECISION_REPORT_OTHER_PROJECT"


def test_the_cli_refuses_a_report_from_another_project(bound_worktree, tmp_path, capsys):
    repo, _paths = bound_worktree
    outside = tmp_path / "another-project.md"
    outside.write_text("a report from somewhere else", encoding="utf-8")

    with pytest.raises(SystemExit) as exited:
        main(["decision_append", str(repo), "DECISION", "{}", "--report", str(outside)])

    assert exited.value.code == 99
    assert "another-project.md" in capsys.readouterr().err


def test_a_missing_report_is_refused(bound_worktree):
    repo, paths = bound_worktree

    with pytest.raises(CheError) as raised:
        bind_report_reference(str(repo), "{}", str(Path(paths["CHE_WORKSPACE_SHARED"]) / "reports" / "absent.md"))

    assert raised.value.code == "DECISION_REPORT_NOT_FOUND"


# ---------------------------------------------------------------------------------------------
# An explicit window is honoured, including the empty one (--last 0)
# ---------------------------------------------------------------------------------------------


def test_last_zero_returns_no_entries(bound_worktree, capsys):
    repo, _paths = bound_worktree
    main(["decision_append", str(repo), "DECISION", json.dumps({"n": 1})])
    main(["decision_append", str(repo), "DECISION", json.dumps({"n": 2})])
    capsys.readouterr()

    assert filter_decisions(str(repo), last=0) == []
    assert len(filter_decisions(str(repo), last=1)) == 1
    assert len(filter_decisions(str(repo))) == 2
