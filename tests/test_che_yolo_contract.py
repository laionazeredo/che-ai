"""Contract test for /che-yolo — the autonomous end-to-end path.

The command is prose, so nothing fails at runtime when a safety anchor disappears: the next edit
quietly turns "ship behind five gates, then ask a human" into "merge whatever is green". These
assertions pin the anchors that make the autonomy bounded.
"""

from __future__ import annotations

from pathlib import Path

import pytest

CHE_ROOT = Path(__file__).resolve().parent.parent

COMMAND = "commands/che-yolo.md"
SKILL = "skills/che-yolo/SKILL.md"
ROUTER = "CHE_COMMANDS.md"

ANCHORS = {
    COMMAND: [
        "che-yolo",
        "Approved SPEC",
        "gh auth status",
        "che-context dossier",
        "Mode B",
        "--attach",
    ],
    SKILL: [
        "Approved SPEC",
        "REVIEW_MODE=FINAL",
        "che manual-plan validate",
        "0.9.1",
        "che-ship",
        "che-manual-test-executor",
        "gh pr comment",
        "gh pr ready",
        "one vertical slice = one commit",
        "Never merges",
        "Windows and shell portability",
        "che-context",
        "YOLO_SPEC_AUTOGEN",
        "--attach",
        "MAX_REVIEW_ITERS",
        "gh pr checks",
        "no local path ever reaches GitHub",
        "Never creates a release",
    ],
    ROUTER: [
        "`/che-yolo`",
        "`che-yolo`",
        "never merges",
        "che-context dossier",
        "--attach",
    ],
}


def _read(relative: str) -> str:
    return (CHE_ROOT / relative).read_text(encoding="utf-8")


@pytest.mark.parametrize("relative,anchor", [(f, a) for f, anchors in ANCHORS.items() for a in anchors])
def test_yolo_keeps_its_contract_anchors(relative: str, anchor: str) -> None:
    assert anchor in _read(relative), f"{relative} lost the contract anchor: {anchor!r}"


@pytest.mark.parametrize("relative", [COMMAND, SKILL])
def test_yolo_never_merges_or_force_pushes(relative: str) -> None:
    text = _read(relative).lower()
    assert "gh pr merge" not in text, f"{relative} must never merge the PR"
    assert "--force" not in text, f"{relative} must never force-push"


def test_yolo_never_uses_a_release_for_evidence() -> None:
    text = _read(SKILL).lower()
    assert "gh release" not in text, "evidence must ride on `gh pr comment --attach`, not a release"
    assert "releases/download" not in text, "evidence URLs must not point at release assets"


def test_yolo_evidence_is_media_only() -> None:
    text = _read(SKILL).lower()
    assert "images and" in text and "videos only" in text, "must state --attach is images/videos only"
    assert "cannot be attached" in text, "must state non-media files cannot be attached"
    assert "zip/gz/tgz" not in text, "must not claim zip/gz/tgz can be attached"


def test_yolo_skill_frontmatter_names_the_skill() -> None:
    text = _read(SKILL)
    assert text.startswith("---\n")
    assert 'name: "che-yolo"' in text
