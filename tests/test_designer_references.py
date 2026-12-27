"""Tests for the OpenPencil connector + backend contract (T7 · F6 — B-7 + R7).

Contract:
- B-7 (positive): the 3 missing references exist; every `references/*.md` path
  cited by skills/che-social-ui-designer/SKILL.md resolves on disk; the
  OpenPencil save_file/export_svg targets resolve under <wt>/design/.
"""

from __future__ import annotations

import re
from pathlib import Path

_CHE_HOME = Path(__file__).resolve().parent.parent
_SKILL = _CHE_HOME / "skills" / "che-social-ui-designer" / "SKILL.md"

_REF_RE = re.compile(r"references/[a-zA-Z0-9_/.-]+\.md")

_THREE_REFS = (
    _CHE_HOME / "skills" / "che-social-ui-designer" / "references" / "DESIGN_BACKEND_CONTRACT.md",
    _CHE_HOME / "skills" / "che-social-ui-designer" / "references" / "backends" / "OPENPENCIL.md",
    _CHE_HOME / "skills" / "che-social-ui-designer" / "references" / "backends" / "FIGMA.md",
)

_REUSE_INVENTORY = _CHE_HOME / "skills" / "che-social-ui-designer" / "references" / "REUSE_INVENTORY.md"


def test_three_missing_references_exist() -> None:
    for ref in _THREE_REFS:
        assert ref.is_file(), f"missing reference: {ref.relative_to(_CHE_HOME)}"


def test_skill_cited_references_all_resolve() -> None:
    """Every `references/*.md` path cited by SKILL.md must resolve on disk.

    Paths are cited relative to the SKILL.md's own directory
    (`skills/che-social-ui-designer/`), not the worktree root.
    """
    skill_dir = _SKILL.parent
    text = _SKILL.read_text(encoding="utf-8")
    refs = set(_REF_RE.findall(text))
    assert refs, "SKILL.md must cite at least one references/*.md path"

    missing = [r for r in sorted(refs) if not (skill_dir / r).is_file()]
    assert missing == [], f"missing references cited by SKILL.md: {missing!r}"


def test_openpencil_connector_targets_under_design() -> None:
    """The OpenPencil connector config must point save/export targets under <wt>/design/."""
    connector = _CHE_HOME / "domains" / "ux" / "connectors" / "openpencil.config.md"
    assert connector.is_file(), "openpencil.config.md must exist"

    text = connector.read_text(encoding="utf-8")
    assert "design/<sub_product>/source/home.op" in text, "save_file target must be under design/<sub_product>/"
    assert "design/<sub_product>/exports/" in text, "export_svg target must be under design/<sub_product>/"


def _mode_b_rows() -> dict[str, str]:
    """MODE B stage table rows keyed by stage label (e.g. 'SPEC GATE-1', 'STAGE B2')."""
    text = _SKILL.read_text(encoding="utf-8")
    section = text.split("MODE B — UI/UX Feature Design", 1)[1].split("MODE C —", 1)[0]
    rows = {}
    for line in section.splitlines():
        match = re.match(r"\|\s*\*\*(SPEC GATE-1|STAGE B\d)\*\*\s*\|", line)
        if match:
            rows[match.group(1)] = line
    return rows


def test_reuse_inventory_reference_exists_and_defines_decisions() -> None:
    """The reuse inventory reference exists and names the three decisions and the rules for B2/B3."""
    assert _REUSE_INVENTORY.is_file(), "missing references/REUSE_INVENTORY.md"
    text = _REUSE_INVENTORY.read_text(encoding="utf-8")
    for needle in ("reuse", "extend", "new", "Searched", "bind-only", "STAGE B3"):
        assert needle in text, f"REUSE_INVENTORY.md must mention {needle!r}"


def test_mode_b_gate_requires_reuse_inventory_in_existing_design_system() -> None:
    """GATE-1 cites the inventory; B2 distinguishes existing design variables from code-only and greenfield sources; B3 follows the inventory."""
    rows = _mode_b_rows()
    assert "references/REUSE_INVENTORY.md" in rows["SPEC GATE-1"]
    assert "bind-only" in rows["STAGE B2"]
    assert "new" in rows["STAGE B3"] and "inventory" in rows["STAGE B3"]


def test_mode_b_greenfield_and_responsive_reuse_are_distinct() -> None:
    """Greenfield remains runnable and inventory-backed design requires evidence."""
    rows = _mode_b_rows()
    assert "No pre-run token source" in rows["STAGE B2"]
    assert "For greenfield, create the components specified in the approved spec" in rows["STAGE B3"]
    assert "narrow and wide breakpoint" in rows["STAGE B3"]


def test_reuse_inventory_packaged_copy_matches_source() -> None:
    """The packaged skill and reference must not diverge from the main copy."""
    mirror = _CHE_HOME / "paperclip" / "package"
    for file in (_SKILL, _REUSE_INVENTORY):
        assert file.read_bytes() == (mirror / file.relative_to(_CHE_HOME)).read_bytes()


def test_reuse_inventory_guards_its_write_paths() -> None:
    """Documentation regression; does not execute a design backend."""
    rules = _REUSE_INVENTORY.read_text(encoding="utf-8")
    for needle in (
        "read-only",
        "code-only",
        "baseline",
        "its own non-empty",
        "stable ID",
        "reapprove",
        "`component` + `new`",
    ):
        assert needle in rules
    rows = _mode_b_rows()
    assert "Before any editor write" in rows["STAGE B1"]
    assert "only when explicitly approved and supported" in rows["STAGE B2"]
    assert "before every write" in rows["STAGE B3"]
