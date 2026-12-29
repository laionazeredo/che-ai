"""Contract tests for the 3-layer duplication hook (posttooluse-3layer-dedup).

The hook warns when a Layer 1 (`user_rules/*.md`) or Layer 2 (`CHE_RULES.md` /
`CHE_COMMANDS.md`) edit restates at least four lines that already live in a Layer 3
`skills/*/SKILL.md`. These tests pin the warning threshold and the exact-line match, so
the cheap line-set implementation cannot drift into counting substrings.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from che_core.hooks import posttooluse_3layer_dedup

RULE_LINES = (
    "RULE_A_BODY_ALPHA",
    "RULE_A_BODY_BETA",
    "RULE_A_BODY_GAMMA",
    "RULE_A_BODY_DELTA",
)


def _make_che_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, skill_body: str) -> Path:
    home = tmp_path / "che"
    skill_dir = home / "skills" / "demo"
    skill_dir.mkdir(parents=True)
    (skill_dir / "SKILL.md").write_text(skill_body, encoding="utf-8")
    (home / "user_rules").mkdir(parents=True)
    monkeypatch.setenv("CHE_HOME", str(home))
    return home


def _edit(path: Path) -> dict:
    return {"toolName": "Edit", "toolArgs": {"file_path": str(path)}}


def test_four_identical_lines_warn(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    home = _make_che_home(tmp_path, monkeypatch, "\n".join(RULE_LINES))
    rule = home / "user_rules" / "rule.md"
    rule.write_text("# title\n" + "\n".join(RULE_LINES) + "\n", encoding="utf-8")

    result = posttooluse_3layer_dedup(_edit(rule))

    assert result["decision"] == "allow"
    assert "3-Layer Architecture HARD STOP" in result["additionalContext"]


def test_three_identical_lines_stay_silent(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    home = _make_che_home(tmp_path, monkeypatch, "\n".join(RULE_LINES))
    rule = home / "user_rules" / "rule.md"
    rule.write_text("# title\n" + "\n".join(RULE_LINES[:3]) + "\n", encoding="utf-8")

    result = posttooluse_3layer_dedup(_edit(rule))

    assert result == {"decision": "allow"}


def test_substrings_are_not_duplicates(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    skill_body = "\n".join(f"prefix {line} suffix" for line in RULE_LINES)
    home = _make_che_home(tmp_path, monkeypatch, skill_body)
    rule = home / "user_rules" / "rule.md"
    rule.write_text("# title\n" + "\n".join(RULE_LINES) + "\n", encoding="utf-8")

    result = posttooluse_3layer_dedup(_edit(rule))

    assert result == {"decision": "allow"}, "only exact line matches count as duplicates"


def test_non_layer_file_is_ignored(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    home = _make_che_home(tmp_path, monkeypatch, "\n".join(RULE_LINES))
    other = home / "skills" / "demo" / "notes.md"
    other.write_text("# title\n" + "\n".join(RULE_LINES) + "\n", encoding="utf-8")

    result = posttooluse_3layer_dedup(_edit(other))

    assert result == {"decision": "allow"}
