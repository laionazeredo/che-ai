"""Tests for the project brain engine: ``che brain scaffold`` / ``show`` / ``capture`` /
``distill`` / ``apply`` / ``ask``.

The brain documents live under the project folder (never the user worktree), so the
tests drive a real bound project through the shared ``bound_worktree`` fixture.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from che_core.brain import (
    CONVENTION_TOPICS,
    NOTE_KINDS,
    UNIVERSAL_SECTIONS,
    apply_ops,
    ask_brain,
    capture_note,
    conventions_path,
    glossary_path,
    list_notes,
    mark_note_distilled,
    notes_dir,
    open_questions,
    parse_glossary,
    parse_sections,
    parse_topics,
    render_conventions_skeleton,
    render_glossary,
    scaffold_conventions,
    show_brain,
)
from che_core.diagnostics import CheError
from che_core.project_layout import get_workspaces_root

WORKTREE = Path(__file__).resolve().parents[1]


def _run_cli(root: Path, *argv: str) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if k != "WORKTREE_ROOT"}
    env["CHE_WORKSPACES_ROOT"] = str(root)
    return subprocess.run(
        [sys.executable, "-m", "che_core.cli", *argv],
        cwd=str(WORKTREE),
        env=env,
        capture_output=True,
        text=True,
    )


def _root(bound_worktree) -> Path:
    return Path(bound_worktree[1]["CHE_PROJECT_DIR"]).parent


def _insert(term: str = "Envelope", definition: str = "A handoff contract") -> dict:
    return {"glossary": [{"op": "insert", "term": term, "definition": definition}]}


# --- scaffold + show ---------------------------------------------------------


def test_skeleton_contains_every_canonical_section():
    text = render_conventions_skeleton("acme", "engineering")
    for index, title in enumerate(UNIVERSAL_SECTIONS, start=1):
        assert f"## {index}. {title}" in text


def test_skeleton_contains_the_domain_specific_authoring_topics():
    text = render_conventions_skeleton("acme", "engineering")
    assert "### 5.1 Code Style" in text
    for topic in CONVENTION_TOPICS["engineering"]:
        assert topic in text


def test_skeleton_is_deterministic():
    assert render_conventions_skeleton("acme", "devops") == render_conventions_skeleton("acme", "devops")


def test_parse_sections_round_trips_the_skeleton():
    sections = parse_sections(render_conventions_skeleton("acme", "business"))
    assert list(sections) == [f"{i}. {t}" for i, t in enumerate(UNIVERSAL_SECTIONS, start=1)]


def test_parse_sections_rejects_a_duplicate_heading():
    with pytest.raises(AssertionError):
        parse_sections("## 1. Scope & Precedence\n\nbody\n\n## 1. Scope & Precedence\n\nagain\n")


def test_scaffold_creates_the_file_then_is_idempotent(bound_worktree, monkeypatch):
    monkeypatch.delenv("WORKTREE_ROOT", raising=False)
    first = scaffold_conventions("acme", "engineering")
    path = conventions_path("acme", "engineering")
    assert first["created"] is True and path.is_file()
    before = path.read_bytes()

    second = scaffold_conventions("acme", "engineering")
    assert second["created"] is False
    assert path.read_bytes() == before


def test_show_returns_the_sections_of_a_scaffolded_domain(bound_worktree, monkeypatch):
    monkeypatch.delenv("WORKTREE_ROOT", raising=False)
    scaffold_conventions("acme", "engineering")
    shown = show_brain("acme", "engineering")
    assert shown["exists"] is True
    assert len(shown["sections"]) == len(UNIVERSAL_SECTIONS)


def test_show_on_an_empty_project_returns_empty_without_creating_a_file(bound_worktree, monkeypatch):
    monkeypatch.delenv("WORKTREE_ROOT", raising=False)
    shown = show_brain("acme", "devops")
    assert shown["exists"] is False and shown["sections"] == {}
    assert not conventions_path("acme", "devops").is_file()


def test_show_inventory_lists_only_domains_that_have_conventions(bound_worktree, monkeypatch):
    monkeypatch.delenv("WORKTREE_ROOT", raising=False)
    assert show_brain("acme")["domains"] == []
    scaffold_conventions("acme", "product")
    assert [entry["domain"] for entry in show_brain("acme")["domains"]] == ["product"]


def test_unknown_domain_is_rejected(bound_worktree):
    with pytest.raises(CheError) as exc:
        scaffold_conventions("acme", "not-a-domain")
    assert exc.value.code == "INVALID_DOMAIN"


def test_unknown_project_is_rejected(che_ws_root):
    with pytest.raises(CheError) as exc:
        scaffold_conventions("ghost", "engineering")
    assert exc.value.code == "UNKNOWN_PROJECT"


def test_scaffold_refuses_a_target_inside_the_worktree(bound_worktree, monkeypatch):
    monkeypatch.setenv("WORKTREE_ROOT", str(get_workspaces_root()))
    with pytest.raises(CheError) as exc:
        scaffold_conventions("acme", "engineering")
    assert exc.value.code == "STORAGE_BOUNDARY_VIOLATION"


def test_cli_scaffold_then_show_end_to_end(bound_worktree):
    root = _root(bound_worktree)

    scaffold = _run_cli(root, "brain", "scaffold", "--project", "acme", "--domain", "engineering")
    assert scaffold.returncode == 0, scaffold.stderr

    shown = _run_cli(root, "brain", "show", "--project", "acme", "--domain", "engineering")
    assert shown.returncode == 0, shown.stderr
    assert "## 11. Gaps & Open Questions" in shown.stdout


def test_cli_rejects_an_unknown_domain(bound_worktree):
    root = _root(bound_worktree)
    result = _run_cli(root, "--json", "brain", "scaffold", "--project", "acme", "--domain", "nope")
    assert result.returncode == 2
    assert "INVALID_DOMAIN" in result.stdout


# --- apply change-set engine -------------------------------------------------


def test_apply_dry_run_shows_a_diff_without_writing(bound_worktree, monkeypatch):
    monkeypatch.delenv("WORKTREE_ROOT", raising=False)
    apply_ops("acme", _insert("Gate", "A blocking decision point"), dry_run=False)
    before = glossary_path("acme").read_bytes()

    preview = apply_ops("acme", _insert("Envelope"), dry_run=True)
    assert preview["dry_run"] is True and preview["applied"] is False
    assert "Envelope" in preview["changes"][0]["diff"]
    assert glossary_path("acme").read_bytes() == before


def test_apply_inserts_a_term_and_show_lists_it(bound_worktree, monkeypatch):
    monkeypatch.delenv("WORKTREE_ROOT", raising=False)
    assert apply_ops("acme", _insert(), dry_run=False)["applied"] is True
    assert "Envelope" in glossary_path("acme").read_text(encoding="utf-8")
    assert "envelope" in show_brain("acme")["glossary"]


def test_apply_rejects_an_insert_of_an_existing_term_case_insensitively(bound_worktree, monkeypatch):
    monkeypatch.delenv("WORKTREE_ROOT", raising=False)
    apply_ops("acme", _insert("Gate", "A blocking decision point"), dry_run=False)
    before = glossary_path("acme").read_bytes()
    with pytest.raises(CheError) as exc:
        apply_ops("acme", _insert("gate", "Other"), dry_run=False)
    assert exc.value.code == "BRAIN_CONFLICT"
    assert glossary_path("acme").read_bytes() == before


def test_apply_rejects_update_and_delete_of_a_missing_term(bound_worktree, monkeypatch):
    monkeypatch.delenv("WORKTREE_ROOT", raising=False)
    apply_ops("acme", _insert("Gate"), dry_run=False)
    before = glossary_path("acme").read_bytes()
    for op in ({"op": "update", "term": "Foo", "definition": "y"}, {"op": "delete", "term": "Foo"}):
        with pytest.raises(CheError) as exc:
            apply_ops("acme", {"glossary": [op]}, dry_run=False)
        assert exc.value.code == "BRAIN_CONFLICT"
    assert glossary_path("acme").read_bytes() == before


def test_cli_apply_dry_run_then_confirm_writes(bound_worktree):
    root = _root(bound_worktree)
    ops = '{"glossary":[{"op":"insert","term":"Envelope","definition":"A handoff contract"}]}'

    dry = _run_cli(root, "brain", "apply", "--project", "acme", "--ops", ops)
    assert dry.returncode == 0, dry.stderr
    assert "Envelope" in dry.stdout
    assert not glossary_path("acme").is_file()

    applied = _run_cli(root, "brain", "apply", "--project", "acme", "--ops", ops, "--no-dry-run", "--confirm")
    assert applied.returncode == 0, applied.stderr
    assert glossary_path("acme").is_file()


def test_cli_apply_requires_confirm_to_write(bound_worktree):
    root = _root(bound_worktree)
    ops = '{"glossary":[{"op":"insert","term":"Envelope","definition":"x"}]}'
    result = _run_cli(root, "brain", "apply", "--project", "acme", "--ops", ops, "--no-dry-run")
    assert result.returncode == 2
    assert not glossary_path("acme").is_file()


# --- conventions topic ops + fail-closed -------------------------------------


def test_apply_update_topic_changes_only_that_topic(bound_worktree, monkeypatch):
    monkeypatch.delenv("WORKTREE_ROOT", raising=False)
    scaffold_conventions("acme", "engineering")
    path = conventions_path("acme", "engineering")
    before = parse_sections(path.read_text(encoding="utf-8"))

    ops = {
        "conventions": [{"domain": "engineering", "op": "update_topic", "topic": "CI Gates", "body": "ruff + pytest."}]
    }
    apply_ops("acme", ops, dry_run=False)

    after = parse_sections(path.read_text(encoding="utf-8"))
    assert after["5. Authoring Rules"] != before["5. Authoring Rules"]
    for key in before:
        if key != "5. Authoring Rules":
            assert after[key] == before[key]
    assert "ruff + pytest." in after["5. Authoring Rules"]


def test_apply_insert_topic_appends_without_renumbering(bound_worktree, monkeypatch):
    monkeypatch.delenv("WORKTREE_ROOT", raising=False)
    scaffold_conventions("acme", "engineering")
    path = conventions_path("acme", "engineering")
    before = parse_topics(parse_sections(path.read_text(encoding="utf-8"))["5. Authoring Rules"])

    ops = {
        "conventions": [
            {"domain": "engineering", "op": "insert_topic", "topic": "Release Notes", "body": "One line per change."}
        ]
    }
    apply_ops("acme", ops, dry_run=False)

    after = parse_topics(parse_sections(path.read_text(encoding="utf-8"))["5. Authoring Rules"])
    assert [title for title, _ in after] == [title for title, _ in before] + ["Release Notes"]
    assert after[-1][1] == "One line per change."


def test_apply_rejects_an_unknown_topic(bound_worktree, monkeypatch):
    monkeypatch.delenv("WORKTREE_ROOT", raising=False)
    scaffold_conventions("acme", "engineering")
    path = conventions_path("acme", "engineering")
    before = path.read_bytes()
    ops = {"conventions": [{"domain": "engineering", "op": "update_topic", "topic": "Nope", "body": "x"}]}
    with pytest.raises(CheError) as exc:
        apply_ops("acme", ops, dry_run=False)
    assert exc.value.code == "BRAIN_CONFLICT"
    assert path.read_bytes() == before


def test_apply_rejects_a_conventions_op_without_a_scaffolded_domain(bound_worktree, monkeypatch):
    monkeypatch.delenv("WORKTREE_ROOT", raising=False)
    ops = {"conventions": [{"domain": "devops", "op": "insert_topic", "topic": "New", "body": "x"}]}
    with pytest.raises(CheError) as exc:
        apply_ops("acme", ops, dry_run=False)
    assert exc.value.code == "BRAIN_CONFLICT"


def test_cli_apply_rejects_malformed_ops_json(bound_worktree):
    root = _root(bound_worktree)
    result = _run_cli(root, "--json", "brain", "apply", "--project", "acme", "--ops", "{not json")
    assert result.returncode == 2
    assert "BRAIN_INPUT_INVALID" in result.stdout


def test_cli_apply_reads_ops_from_a_file(bound_worktree, tmp_path):
    root = _root(bound_worktree)
    ops_file = tmp_path / "ops.json"
    ops_file.write_text('{"glossary":[{"op":"insert","term":"Envelope","definition":"x"}]}', encoding="utf-8")
    result = _run_cli(root, "brain", "apply", "--project", "acme", "--ops", f"@{ops_file}")
    assert result.returncode == 0, result.stderr


def test_cli_apply_reports_a_missing_ops_file_actionably(bound_worktree):
    root = _root(bound_worktree)
    result = _run_cli(root, "--json", "brain", "apply", "--project", "acme", "--ops", "@/no/such/ops.json")
    assert result.returncode == 2
    assert "BRAIN_INPUT_INVALID" in result.stdout


# --- capture + inventory -----------------------------------------------------


def test_capture_writes_a_note_outside_the_worktree_and_lists_it(bound_worktree, monkeypatch):
    monkeypatch.delenv("WORKTREE_ROOT", raising=False)
    res = capture_note("acme", "Budget agreed at 12k.", title="Kickoff meeting", kind="meeting", source="2026-01-05")
    path = Path(res["path"])
    assert path.is_file() and path.parent == notes_dir("acme")
    assert "status: raw" in path.read_text(encoding="utf-8")

    notes = show_brain("acme")["notes"]
    assert [note["name"] for note in notes] == [path.name]
    assert notes[0]["type"] == "meeting" and notes[0]["title"] == "Kickoff meeting" and notes[0]["status"] == "raw"


def test_capture_rejects_empty_text(bound_worktree):
    with pytest.raises(CheError) as exc:
        capture_note("acme", "   ")
    assert exc.value.code == "BRAIN_INPUT_INVALID"


def test_capture_rejects_an_unknown_kind(bound_worktree):
    with pytest.raises(CheError) as exc:
        capture_note("acme", "text", kind="rumour")
    assert exc.value.code == "BRAIN_INPUT_INVALID"


def test_default_note_kinds_cover_the_common_capture_intents():
    assert set(NOTE_KINDS) == {"meeting", "doc", "question", "note"}


def test_list_notes_is_empty_before_anything_is_captured(bound_worktree):
    assert list_notes("acme") == []


def test_cli_capture_from_text_then_show_lists_the_note(bound_worktree):
    root = _root(bound_worktree)
    captured = _run_cli(root, "brain", "capture", "--project", "acme", "--text", "Ship Friday.", "--title", "Standup")
    assert captured.returncode == 0, captured.stderr

    shown = _run_cli(root, "brain", "show", "--project", "acme")
    assert shown.returncode == 0, shown.stderr
    assert "Standup" in shown.stdout


# --- distill marking ---------------------------------------------------------


def test_mark_note_distilled_flips_the_status(bound_worktree, monkeypatch):
    monkeypatch.delenv("WORKTREE_ROOT", raising=False)
    name = Path(capture_note("acme", "body", title="Retro")["path"]).name
    res = mark_note_distilled("acme", name)
    assert res["status"] == "distilled"
    assert show_brain("acme")["notes"][0]["status"] == "distilled"


def test_mark_note_distilled_rejects_a_missing_note(bound_worktree, monkeypatch):
    monkeypatch.delenv("WORKTREE_ROOT", raising=False)
    with pytest.raises(CheError) as exc:
        mark_note_distilled("acme", "20260101-000000-ghost.md")
    assert exc.value.code == "BRAIN_INPUT_INVALID"


def test_cli_apply_marks_a_note_distilled_when_confirmed(bound_worktree):
    root = _root(bound_worktree)
    capture = _run_cli(root, "brain", "capture", "--project", "acme", "--text", "x", "--title", "Meeting")
    assert capture.returncode == 0, capture.stderr
    name = list_notes("acme")[0]["name"]

    ops = '{"glossary":[{"op":"insert","term":"Envelope","definition":"x"}]}'
    _run_cli(root, "brain", "apply", "--project", "acme", "--ops", ops)
    assert list_notes("acme")[0]["status"] == "raw"

    applied = _run_cli(
        root, "brain", "apply", "--project", "acme", "--ops", ops, "--note", name, "--no-dry-run", "--confirm"
    )
    assert applied.returncode == 0, applied.stderr
    assert list_notes("acme")[0]["status"] == "distilled"


# --- ask + open questions ----------------------------------------------------


def test_ask_finds_matches_across_glossary_conventions_and_notes(bound_worktree, monkeypatch):
    monkeypatch.delenv("WORKTREE_ROOT", raising=False)
    scaffold_conventions("acme", "engineering")
    ops = {
        "glossary": [{"op": "insert", "term": "Envelope", "definition": "A handoff contract"}],
        "conventions": [
            {"domain": "engineering", "op": "update_topic", "topic": "CI Gates", "body": "Run ruff on every PR."}
        ],
    }
    apply_ops("acme", ops, dry_run=False)
    capture_note("acme", "We will adopt an Envelope for every handoff.", title="Kickoff")

    res = ask_brain("acme", "envelope")
    where = {hit["where"] for hit in res["hits"]}
    assert "glossary" in where
    assert any(w.startswith("notes/") for w in where)

    ci = ask_brain("acme", "ruff")
    assert any(hit["where"] == "engineering/conventions.md" for hit in ci["hits"])


def test_ask_rejects_an_empty_query(bound_worktree):
    with pytest.raises(CheError) as exc:
        ask_brain("acme", "  ")
    assert exc.value.code == "BRAIN_INPUT_INVALID"


def test_cli_ask_prints_hits(bound_worktree):
    root = _root(bound_worktree)
    _run_cli(root, "brain", "apply", "--project", "acme", "--ops", _json(_insert()), "--no-dry-run", "--confirm")
    result = _run_cli(root, "brain", "ask", "--project", "acme", "--query", "Envelope")
    assert result.returncode == 0, result.stderr
    assert "Envelope" in result.stdout


def test_open_questions_collects_raw_question_notes_and_gap_sections(bound_worktree, monkeypatch):
    monkeypatch.delenv("WORKTREE_ROOT", raising=False)
    scaffold_conventions("acme", "engineering")
    apply_ops(
        "acme",
        {"conventions": [{"domain": "engineering", "op": "update_topic", "topic": "Testing", "body": "TBD."}]},
        dry_run=False,
    )
    capture_note("acme", "Do we support multi-tenant billing?", title="Billing scope", kind="question")

    pending = open_questions("acme")
    assert any(item["where"].startswith("notes/") for item in pending)


# --- determinism + capabilities ----------------------------------------------


def test_glossary_renders_in_canonical_order_without_temp_residue(bound_worktree, monkeypatch):
    monkeypatch.delenv("WORKTREE_ROOT", raising=False)
    ops = {
        "glossary": [
            {"op": "insert", "term": "Zeta", "definition": "z"},
            {"op": "insert", "term": "Alpha", "definition": "a"},
        ]
    }
    apply_ops("acme", ops, dry_run=False)
    text = glossary_path("acme").read_text(encoding="utf-8")
    assert text.index("Alpha") < text.index("Zeta")
    assert list(glossary_path("acme").parent.glob("*.tmp.*")) == []


def test_glossary_render_is_order_independent():
    rows = {
        "alpha": {
            "Term": "Alpha",
            "Definition": "a",
            "Aliases": "",
            "Domain": "",
            "Source": "",
            "Updated": "2026-01-01",
        },
        "zeta": {"Term": "Zeta", "Definition": "z", "Aliases": "", "Domain": "", "Source": "", "Updated": "2026-01-01"},
    }
    forward = render_glossary("acme", dict(rows))
    backward = render_glossary("acme", dict(reversed(list(rows.items()))))
    assert forward == backward


def test_glossary_round_trips_special_characters(bound_worktree, monkeypatch):
    monkeypatch.delenv("WORKTREE_ROOT", raising=False)
    ops = {"glossary": [{"op": "insert", "term": "A|B", "definition": "line one\nline two | pipe"}]}
    apply_ops("acme", ops, dry_run=False)
    terms = parse_glossary(glossary_path("acme").read_text(encoding="utf-8"))
    assert "a|b" in terms
    assert terms["a|b"]["Definition"] == "line one line two | pipe"


def test_capabilities_lists_the_brain_commands(bound_worktree):
    root = _root(bound_worktree)
    result = _run_cli(root, "--json", "capabilities")
    assert result.returncode == 0, result.stderr
    for name in (
        '"brain scaffold"',
        '"brain show"',
        '"brain apply"',
        '"brain capture"',
        '"brain distill"',
        '"brain ask"',
    ):
        assert name in result.stdout


def _json(mapping: dict) -> str:
    import json

    return json.dumps(mapping)
