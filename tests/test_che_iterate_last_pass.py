"""Contract test for che-iterate and che-last-pass, plus the enriched che-ship gate.

All three are process rules: deleting their invariants breaks nothing at runtime, so these
assertions are the only thing that turns silent drift into a CI failure. Mirrors the shape of
``tests/test_che_simplify_refactor.py`` — one anchor list per skill, a ``COMMANDS`` map asserting
each command file invokes its skill, and the ``CHE_COMMANDS.md`` heavy-command count.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

CHE_ROOT = Path(__file__).resolve().parent.parent

ITERATE = "skills/che-iterate/SKILL.md"
LAST_PASS = "skills/che-last-pass/SKILL.md"
SHIP = "skills/che-ship/SKILL.md"

ITERATE_ANCHORS = [
    "che-developer",
    "mini-envelope",
    "CAN TOUCH",
    "CAN CREATE",
    "CANNOT TOUCH",
    "§3.5",
    "git status --porcelain",
    "che compute_paths",
    "CHE_WORKSPACE_SHARED",
    "NEVER merges",
]

LAST_PASS_ANCHORS = [
    "che-code-review",
    "CRITICAL",
    "HIGH",
    "headRefOid",
    "--json body",
    "observability",
    "performance",
    "push",
    "NEVER merges",
    "force-push",
    "che compute_paths",
    "CHE_WORKSPACE_SHARED",
]

# The enriched post-increment consistency gate added to che-ship. It is the only guard that
# catches a diff which is complete yet still ships a silent documentation / observability /
# env-var / broken-pre-existing-test gap, so its anchors must survive every future edit.
SHIP_ANCHORS = [
    "CANONICAL 5-PASS ORDER",
    "0.9.4b",
    "POST-INCREMENT CONSISTENCY",
    "observability",
    "affected tests",
    "env-var",
    "SKIPPED (no runner detected)",
]

COMMANDS = {
    "commands/che-iterate.md": "che-iterate",
    "commands/che-last-pass.md": "che-last-pass",
}


def _read(relative: str) -> str:
    return (CHE_ROOT / relative).read_text(encoding="utf-8")


@pytest.mark.parametrize("anchor", ITERATE_ANCHORS)
def test_iterate_keeps_its_anchors(anchor: str) -> None:
    assert anchor in _read(ITERATE), f"che-iterate lost the anchor: {anchor!r}"


@pytest.mark.parametrize("anchor", LAST_PASS_ANCHORS)
def test_last_pass_keeps_its_anchors(anchor: str) -> None:
    assert anchor in _read(LAST_PASS), f"che-last-pass lost the anchor: {anchor!r}"


@pytest.mark.parametrize("relative,skill", COMMANDS.items())
def test_command_invokes_its_skill(relative: str, skill: str) -> None:
    assert skill in _read(relative), f"{relative} no longer invokes {skill}"


@pytest.mark.parametrize("anchor", SHIP_ANCHORS)
def test_ship_keeps_the_post_increment_gate_anchors(anchor: str) -> None:
    assert anchor in _read(SHIP), f"che-ship lost the post-increment gate anchor: {anchor!r}"


def test_che_commands_lists_both() -> None:
    commands = _read("CHE_COMMANDS.md")

    assert "/che-iterate" in commands
    assert "/che-last-pass" in commands


def _category_a_counts(text: str) -> tuple[int, int]:
    """Return (advertised, actual) row counts for the Category A table."""
    lines = text.splitlines()
    heading = next(line for line in lines if line.startswith("### Category A"))
    advertised = int(re.search(r"\d+", heading).group())
    actual = 0
    for line in lines[lines.index(heading) + 1 :]:
        if line.startswith("###"):
            break
        if line.startswith("| `/che-"):
            actual += 1
    return advertised, actual


def test_che_commands_advertised_count_matches_the_table() -> None:
    advertised, actual = _category_a_counts(_read("CHE_COMMANDS.md"))

    assert advertised == actual, f"CHE_COMMANDS.md advertises {advertised} heavy commands but lists {actual} rows"
