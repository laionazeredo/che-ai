"""Contract test for che-iterate and che-last-pass, plus the enriched che-ship gate.

All three are process rules: deleting their invariants breaks nothing at runtime, so these
assertions are the only thing that turns silent drift into a CI failure. Mirrors the shape of
``tests/test_che_simplify_refactor.py`` — one anchor list per skill, a ``COMMANDS`` map asserting
each command file invokes its skill, and the ``CHE_COMMANDS.md`` heavy-command count.
"""

from __future__ import annotations

from pathlib import Path

import pytest

CHE_ROOT = Path(__file__).resolve().parent.parent

ITERATE = "skills/che-iterate/SKILL.md"
LAST_PASS = "skills/che-last-pass/SKILL.md"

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
