"""Tests for the agent-facing brain layer: the skill, the command and the phase step.

Kept separate from ``test_brain.py`` (the engine) so the two layers ship as independent
reviewable units: this file asserts declarative content, not runtime behaviour.
"""

from __future__ import annotations

from pathlib import Path

import pytest

WORKTREE = Path(__file__).resolve().parents[1]

PHASE_SKILLS = ["che-spec", "che-architect", "che-archeology", "che-act"]


def test_brain_skill_and_command_exist():
    assert (WORKTREE / "skills" / "che-brain" / "SKILL.md").is_file()
    assert (WORKTREE / "commands" / "che-brain.md").is_file()


@pytest.mark.parametrize("skill", PHASE_SKILLS)
def test_phase_skills_carry_the_brain_step(skill):
    text = (WORKTREE / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")
    assert "PROJECT BRAIN STEP" in text
    assert "che brain apply" in text
    assert "keep / alter / revert" in text
    assert "no-op" in text
