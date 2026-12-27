"""Tests for the flat project/worktree layout (Sep 2026 flattening).

The L1 "workspace" grouping level was retired: a project lives directly under
``CHE_WORKSPACES_ROOT`` and only a *worktree* binds a filesystem path. These tests
cover the new project lifecycle plus the CLI acceptance criteria.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from che_core.diagnostics import CheError
from che_core.hooks import posttooluse_git_worktree
from che_core.project_layout import DOMAIN_SLUGS, get_project_dir, get_trash_dir, get_workspaces_root
from che_core.workspaces import (
    audit_storage,
    cleanup_worktree_l3,
    ensure_worktree_l3_dirs,
    init_project,
    list_projects,
    list_trash,
    prune_storage,
    purge_trash,
    remove_project,
    restore_project,
)
from che_core.worktrees import add_worktree, find_worktree_by_path, list_worktrees, worktree_exists
from tests.conftest import isolated_git_env, make_git_repo

CHE_CLI_CMD = [sys.executable, "-m", "che_core.cli"]

PROJECT_DOCS = ("architecture.md", "project_profile.md", "product_context.md", "roadmap.md")


@pytest.fixture(autouse=True)
def _isolate_workspaces_root(tmp_path, monkeypatch) -> Path:
    """Pin CHE_WORKSPACES_ROOT to a tmp dir — never touch the real ~/.che-workspaces."""
    isolated = tmp_path / "che-ws-test"
    isolated.mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("CHE_WORKSPACES_ROOT", str(isolated))
    return isolated


def _run_cli(*args):
    """Runs the Che CLI and returns (exit_code, stdout, stderr)."""
    proc = subprocess.run(CHE_CLI_CMD + list(args), capture_output=True, text=True, env={**os.environ}, check=False)
    return proc.returncode, proc.stdout.strip(), proc.stderr.strip()


def _parse_json(s):
    try:
        return json.loads(s)
    except json.JSONDecodeError:
        return None


def _add_origin(repo: Path, url: str) -> None:
    subprocess.run(
        ["git", "-C", str(repo), "remote", "add", "origin", url],
        check=True,
        capture_output=True,
        env=isolated_git_env(),
    )


# --- CLI acceptance criteria --------------------------------------------------


def test_cli_project_init_creates_flat_skeleton(tmp_path, _isolate_workspaces_root):
    """`che project init <git-repo> --slug acme` → exit 0, durable docs, and a LAZY tree.

    Only the docs and ``roles/index.md`` are written eagerly; the 8 domain folders,
    ``_db/`` and ``worktrees/`` appear on first use, so init must not create them.
    """
    repo = make_git_repo(tmp_path / "repo")
    code, out, err = _run_cli("project", "init", str(repo), "--slug", "acme")
    assert code == 0, f"exit={code} stderr={err}"
    data = _parse_json(out)
    assert data["initialised"] is True

    project_dir = _isolate_workspaces_root / "acme"
    assert Path(data["project_dir"]) == project_dir
    assert sorted(data["canonical_domains"]) == sorted(DOMAIN_SLUGS)
    for doc in PROJECT_DOCS:
        assert (project_dir / doc).is_file(), f"missing durable doc: {doc}"
    assert (project_dir / "roles" / "index.md").is_file()
    # Lazy skeleton: no empty domain folders, no _db/, no worktrees/ up front.
    for domain in DOMAIN_SLUGS:
        assert not (project_dir / domain).exists(), f"domain folder should be lazy: {domain}"
    assert not (project_dir / "worktrees").exists()
    assert not (project_dir / "_db").exists()


def test_cli_worktree_add_reuses_existing_tree_on_second_run(tmp_path, _isolate_workspaces_root):
    """`che worktree add` is idempotent: the second run reports reused=true and does not duplicate."""
    repo = make_git_repo(tmp_path / "repo")
    assert _run_cli("project", "init", str(repo), "--slug", "acme")[0] == 0

    code, out, err = _run_cli("worktree", "add", str(repo), "--project", "acme", "--name", "main")
    assert code == 0, f"exit={code} stderr={err}"
    first = _parse_json(out)
    assert first["added"] is True
    assert first["reused"] is False

    worktree_dir = _isolate_workspaces_root / "acme" / "worktrees" / "main"
    assert worktree_dir.is_dir()
    assert Path(first["worktree_dir"]) == worktree_dir

    code2, out2, err2 = _run_cli("worktree", "add", str(repo), "--project", "acme", "--name", "main")
    assert code2 == 0, f"exit={code2} stderr={err2}"
    second = _parse_json(out2)
    assert second["reused"] is True
    assert second["added"] is False
    assert Path(second["worktree_dir"]) == worktree_dir
    # The same tree was reused, not duplicated.
    assert sorted(p.name for p in worktree_dir.parent.iterdir()) == ["main"]


def test_cli_worktree_list_lists_bound_worktree_without_sessions_folder(tmp_path, _isolate_workspaces_root):
    """`che worktree list --project acme` → exit 0, lists the binding, no sessions/ inside it."""
    repo = make_git_repo(tmp_path / "repo")
    assert _run_cli("project", "init", str(repo), "--slug", "acme")[0] == 0
    assert _run_cli("worktree", "add", str(repo), "--project", "acme", "--name", "main")[0] == 0

    code, out, err = _run_cli("worktree", "list", "--project", "acme")
    assert code == 0, f"exit={code} stderr={err}"
    listed = _parse_json(out)
    assert isinstance(listed, list)
    assert [w["name"] for w in listed] == ["main"]

    worktree_dir = Path(listed[0]["worktree_dir"])
    assert worktree_dir == _isolate_workspaces_root / "acme" / "worktrees" / "main"
    # Sessions live under <project>/.sessions/<id>, never inside the reusable worktree folder.
    assert not (worktree_dir / "sessions").exists()


def test_cli_worktree_add_refuses_non_git_path(tmp_path, _isolate_workspaces_root):
    """A non-git path is a usage error (exit 2) and must not create the worktree folder."""
    repo = make_git_repo(tmp_path / "repo")
    assert _run_cli("project", "init", str(repo), "--slug", "acme")[0] == 0

    not_a_repo = tmp_path / "not-a-git-repo"
    not_a_repo.mkdir()
    code, _out, err = _run_cli("worktree", "add", str(not_a_repo), "--project", "acme", "--name", "x")
    assert code == 2, f"expected usage exit 2, got {code}: {err}"
    assert not (_isolate_workspaces_root / "acme" / "worktrees" / "x").exists()


def test_cli_project_init_twice_preserves_edited_roadmap(tmp_path, _isolate_workspaces_root):
    """Re-running `che project init` must not rewrite an already-edited roadmap.md."""
    repo = make_git_repo(tmp_path / "repo")
    assert _run_cli("project", "init", str(repo), "--slug", "acme")[0] == 0

    roadmap = _isolate_workspaces_root / "acme" / "roadmap.md"
    edited = "# Roadmap — hand edited\n\nNow: ship the flat layout.\n"
    roadmap.write_text(edited, encoding="utf-8")

    assert _run_cli("project", "init", str(repo), "--slug", "acme")[0] == 0
    assert roadmap.read_text(encoding="utf-8") == edited


def test_cli_project_audit_and_prune(tmp_path, _isolate_workspaces_root):
    """`che project audit` reports; `che project prune` is dry-run then confirm-gated."""
    repo = make_git_repo(tmp_path / "repo")
    assert _run_cli("project", "init", str(repo), "--slug", "acme")[0] == 0
    empty_domain = _isolate_workspaces_root / "acme" / "engineering"
    empty_domain.mkdir()

    code, out, err = _run_cli("project", "audit")
    assert code == 0, f"exit={code} stderr={err}"
    data = _parse_json(out)
    assert Path(data["root"]) == _isolate_workspaces_root
    assert [p["slug"] for p in data["projects"]] == ["acme"]
    assert str(empty_domain) in data["waste"]["empty_dirs"]

    # Applying without --confirm is refused (usage exit 2) and moves nothing.
    code, _out, err = _run_cli("project", "prune", "--no-dry-run")
    assert code == 2, f"expected usage exit 2, got {code}: {err}"
    assert empty_domain.is_dir()

    code, out, err = _run_cli("project", "prune", "--no-dry-run", "--confirm")
    assert code == 0, f"exit={code} stderr={err}"
    assert _parse_json(out)["applied"] is True
    assert not empty_domain.exists()


# --- Project lifecycle (in-process) -------------------------------------------


def test_init_project_refuses_non_git_path(tmp_path, _isolate_workspaces_root):
    plain = tmp_path / "plain"
    plain.mkdir()
    with pytest.raises(CheError) as exc:
        init_project(str(plain), slug="acme")
    assert exc.value.code == "NOT_A_GIT_REPOSITORY"
    assert exc.value.exit_code == 2
    assert not (_isolate_workspaces_root / "acme").exists()


def test_init_project_refuses_a_repo_inside_the_storage_root(tmp_path, _isolate_workspaces_root):
    """A repository that fell inside ~/.che-workspaces is a boundary violation, not a project."""
    inside = make_git_repo(_isolate_workspaces_root / "sneaky-repo")
    with pytest.raises(CheError) as exc:
        init_project(str(inside), slug="acme")
    assert exc.value.code == "REPO_INSIDE_STORAGE_ROOT"
    assert exc.value.exit_code == 99
    assert not (_isolate_workspaces_root / "acme").exists()


def test_add_worktree_refuses_a_repo_inside_the_storage_root(tmp_path, _isolate_workspaces_root):
    """`che worktree add` must refuse a repo path that fell inside the storage root."""
    outside = make_git_repo(tmp_path / "repo")
    init_project(str(outside), slug="acme")

    inside = make_git_repo(_isolate_workspaces_root / "stray-checkout")
    with pytest.raises(CheError) as exc:
        add_worktree("acme", str(inside), "leak")
    assert exc.value.code == "REPO_INSIDE_STORAGE_ROOT"
    assert exc.value.exit_code == 99
    assert not (_isolate_workspaces_root / "acme" / "worktrees" / "leak").exists()


@pytest.mark.parametrize("bad_slug", ["", "   ", "Acme", "with space", "a" * 64])
def test_init_project_refuses_invalid_slug(tmp_path, bad_slug):
    repo = make_git_repo(tmp_path / "repo")
    with pytest.raises(CheError) as exc:
        init_project(str(repo), slug=bad_slug)
    assert exc.value.code == "INVALID_SLUG"
    assert exc.value.exit_code == 2


def test_list_projects_reports_docs_domains_and_worktrees(tmp_path, _isolate_workspaces_root):
    repo = make_git_repo(tmp_path / "repo")
    init_project(str(repo), slug="acme")
    add_worktree("acme", str(repo), "main")

    projects = list_projects()
    assert len(projects) == 1
    entry = projects[0]
    assert entry["slug"] == "acme"
    assert Path(entry["path"]) == _isolate_workspaces_root / "acme"
    assert entry["architecture_exists"] is True
    assert entry["project_profile_exists"] is True
    assert entry["worktrees"] == ["main"]
    # Domains and _db/ are lazy: nothing pre-created them, so the project reports none yet.
    assert entry["domains"] == []
    assert entry["db_files"] == []


def test_remove_project_is_dry_run_by_default_then_trashes_with_manifest(tmp_path):
    repo = make_git_repo(tmp_path / "repo")
    init_project(str(repo), slug="acme")
    project_dir = get_project_dir("acme")

    plan = remove_project("acme")
    assert plan["dry_run"] is True
    assert plan["applied"] is False
    assert project_dir.is_dir()

    # Applying without --confirm is refused (usage exit 2) and changes nothing.
    with pytest.raises(CheError) as exc:
        remove_project("acme", dry_run=False, confirmed=False)
    assert exc.value.code == "REFUSED_WITHOUT_CONFIRM"
    assert exc.value.exit_code == 2
    assert project_dir.is_dir()

    applied = remove_project("acme", dry_run=False, confirmed=True)
    assert applied["applied"] is True
    assert not project_dir.exists()

    trash_path = Path(applied["trash_path"])
    assert trash_path.is_dir()
    assert trash_path.parent == get_trash_dir()
    manifest = json.loads((trash_path / "_MANIFEST.json").read_text(encoding="utf-8"))
    assert manifest["kind"] == "project"
    assert manifest["original_path"] == str(project_dir)
    assert any(entry["slug"] == applied["trash_slug"] for entry in list_trash())


def test_restore_project_moves_the_flat_folder_back(tmp_path):
    repo = make_git_repo(tmp_path / "repo")
    init_project(str(repo), slug="acme")
    project_dir = get_project_dir("acme")
    (project_dir / "roadmap.md").write_text("edited roadmap\n", encoding="utf-8")

    moved = remove_project("acme", dry_run=False, confirmed=True)
    assert not project_dir.exists()

    result = restore_project(moved["trash_slug"])
    assert result["restored"] is True
    assert Path(result["restored_to"]) == project_dir
    assert (project_dir / "roadmap.md").read_text(encoding="utf-8") == "edited roadmap\n"


def test_restore_project_refuses_to_overwrite_existing_target(tmp_path):
    repo = make_git_repo(tmp_path / "repo")
    init_project(str(repo), slug="acme")
    moved = remove_project("acme", dry_run=False, confirmed=True)

    init_project(str(repo), slug="acme")  # recreates the target folder -> conflict
    with pytest.raises(CheError) as exc:
        restore_project(moved["trash_slug"])
    assert exc.value.code == "RESTORE_TARGET_EXISTS"
    assert exc.value.exit_code == 3
    # The trashed copy is left untouched.
    assert (Path(moved["trash_path"]) / "_MANIFEST.json").is_file()


# --- Storage audit & retention ------------------------------------------------


def test_audit_storage_reports_projects_and_every_waste_category(tmp_path, _isolate_workspaces_root):
    root = get_workspaces_root()
    repo = make_git_repo(tmp_path / "repo")
    init_project(str(repo), slug="acme")
    project_dir = root / "acme"

    # Manufacture one of each category the flattening left behind.
    (project_dir / "engineering").mkdir()  # empty eager skeleton folder
    (project_dir / ".sessions" / "ended-empty").mkdir(parents=True)  # ended-but-empty session
    (root / "workspaces" / "Legacy").mkdir(parents=True)  # pre-flattening leftover
    (root / ".tmp").mkdir()
    (root / ".tmp" / "pr_notes.log").write_text("x", encoding="utf-8")
    (root / ".msg.txt").write_text("stray", encoding="utf-8")
    orphan = root / ".state" / "fallback" / "session"
    orphan.mkdir(parents=True)
    (orphan / "notes.md").write_text("orphan", encoding="utf-8")

    audit = audit_storage()
    assert audit["exists"] is True
    assert [p["slug"] for p in audit["projects"]] == ["acme"]
    waste = audit["waste"]
    assert str(project_dir / "engineering") in waste["empty_dirs"]
    assert str(project_dir / ".sessions" / "ended-empty") in waste["empty_sessions"]
    assert str(root / "workspaces") in waste["legacy_workspaces"]
    assert str(root / ".tmp" / "pr_notes.log") in waste["tmp_files"]
    assert str(root / ".msg.txt") in waste["stray_files"]
    assert str(orphan) in waste["orphaned_fallback"]
    assert audit["totals"]["waste_entries"] >= 6
    assert audit["totals"]["reclaimable_bytes"] >= len("orphan")


def test_prune_storage_is_dry_run_by_default_then_trashes_with_manifest(tmp_path, _isolate_workspaces_root):
    root = get_workspaces_root()
    repo = make_git_repo(tmp_path / "repo")
    init_project(str(repo), slug="acme")
    empty_domain = root / "acme" / "engineering"
    empty_domain.mkdir()

    plan = prune_storage()
    assert plan["dry_run"] is True
    assert plan["applied"] is False
    assert empty_domain.is_dir()
    assert any(e["original_path"] == str(empty_domain) for e in plan["entries"])

    applied = prune_storage(dry_run=False, confirmed=True)
    assert applied["applied"] is True
    assert not empty_domain.exists()
    trash_path = Path(applied["trash_path"])
    assert trash_path.parent == get_trash_dir()
    manifest = json.loads((trash_path / "_MANIFEST.json").read_text(encoding="utf-8"))
    assert manifest["kind"] == "prune"
    assert any(m["original_path"] == str(empty_domain) for m in manifest["moved"])


def test_prune_storage_without_confirm_refuses_and_moves_nothing(tmp_path, _isolate_workspaces_root):
    root = get_workspaces_root()
    repo = make_git_repo(tmp_path / "repo")
    init_project(str(repo), slug="acme")
    empty_domain = root / "acme" / "engineering"
    empty_domain.mkdir()

    with pytest.raises(CheError) as exc:
        prune_storage(dry_run=False, confirmed=False)
    assert exc.value.code == "REFUSED_WITHOUT_CONFIRM"
    assert exc.value.exit_code == 2
    assert empty_domain.is_dir()


def _make_idle_session(root: Path, session_id: str, *, days: float) -> Path:
    """A non-empty session folder whose newest write is ``days`` days old."""
    sess = root / "acme" / ".sessions" / session_id
    (sess / "qa").mkdir(parents=True)
    log = sess / "qa" / "notes.log"
    log.write_text("evidence\n", encoding="utf-8")
    stamp = time.time() - days * 86400
    for path in (log, sess / "qa", sess):
        os.utime(path, (stamp, stamp))
    return sess


def test_audit_storage_flags_idle_sessions_only_when_older_than_is_given(tmp_path, _isolate_workspaces_root):
    """Session folders are ephemeral by contract: age-based retention is opt-in."""
    root = get_workspaces_root()
    repo = make_git_repo(tmp_path / "repo")
    init_project(str(repo), slug="acme")
    idle = _make_idle_session(root, "sess-old", days=30)

    fresh = audit_storage()
    assert idle.exists()
    assert idle.as_posix() not in fresh["waste"]["stale_sessions"]

    aged = audit_storage(older_than_days=7)
    assert str(idle) in aged["waste"]["stale_sessions"]


def test_prune_storage_retires_idle_sessions_when_older_than_is_given(tmp_path, _isolate_workspaces_root):
    root = get_workspaces_root()
    repo = make_git_repo(tmp_path / "repo")
    init_project(str(repo), slug="acme")
    idle = _make_idle_session(root, "sess-old", days=30)

    plan = prune_storage(older_than_days=7)
    assert plan["dry_run"] is True
    assert idle.is_dir()
    assert any(e["original_path"] == str(idle) for e in plan["entries"])

    applied = prune_storage(dry_run=False, confirmed=True, older_than_days=7)
    assert applied["applied"] is True
    assert not idle.exists()
    assert any(m["original_path"] == str(idle) for m in applied["moved"])


def test_prune_storage_rejects_a_non_positive_window(tmp_path, _isolate_workspaces_root):
    repo = make_git_repo(tmp_path / "repo")
    init_project(str(repo), slug="acme")

    with pytest.raises(CheError) as exc:
        prune_storage(dry_run=False, confirmed=True, older_than_days=0)
    assert exc.value.code == "INVALID_RETENTION_DAYS"
    assert exc.value.exit_code == 2


def test_purge_trash_deletes_only_entries_older_than_the_threshold(tmp_path, _isolate_workspaces_root):
    """The one real deletion: dry-run first, confirm to apply, age-gated."""
    repo = make_git_repo(tmp_path / "repo")
    init_project(str(repo), slug="acme")

    trash = get_trash_dir()
    trash.mkdir(parents=True, exist_ok=True)
    old_entry = trash / "project--old--20260101-000000"
    old_entry.mkdir()
    manifest = old_entry / "_MANIFEST.json"
    manifest.write_text("{}", encoding="utf-8")
    stamp = time.time() - 30 * 86400
    for path in (manifest, old_entry):
        os.utime(path, (stamp, stamp))
    fresh_entry = trash / "project--fresh--20261227-000000"
    fresh_entry.mkdir()

    plan = purge_trash(7)
    assert plan["dry_run"] is True
    assert plan["applied"] is False
    assert plan["entry_count"] == 1
    assert plan["entries"][0]["slug"] == old_entry.name

    with pytest.raises(CheError) as exc:
        purge_trash(7, dry_run=False, confirmed=False)
    assert exc.value.code == "REFUSED_WITHOUT_CONFIRM"
    assert old_entry.is_dir()

    applied = purge_trash(7, dry_run=False, confirmed=True)
    assert applied["applied"] is True
    assert old_entry.name in applied["purged"]
    assert not old_entry.exists()
    assert fresh_entry.is_dir()


def test_purge_trash_requires_a_positive_window(tmp_path, _isolate_workspaces_root):
    with pytest.raises(CheError) as exc:
        purge_trash(0)
    assert exc.value.code == "INVALID_RETENTION_DAYS"
    assert exc.value.exit_code == 2


def test_audit_storage_reports_non_canonical_and_cache_entries_without_touching_them(
    tmp_path, _isolate_workspaces_root
):
    """Stray root entries are reported for a human to judge — prune never moves them."""
    root = get_workspaces_root()
    repo = make_git_repo(tmp_path / "repo")
    init_project(str(repo), slug="acme")
    project_dir = root / "acme"
    scratch = project_dir / "scratch"
    scratch.mkdir()
    cache = project_dir / "graphify"
    cache.mkdir()
    stray_doc = project_dir / "research_plan.md"
    stray_doc.write_text("notes\n", encoding="utf-8")

    review = audit_storage()["review"]
    assert str(scratch) in review["non_canonical"]
    assert str(stray_doc) in review["non_canonical"]
    assert str(cache) in review["cache_dirs"]
    # Durable docs the layout owns are not flagged.
    assert str(project_dir / "architecture.md") not in review["non_canonical"]

    prune_storage(dry_run=False, confirmed=True)
    assert scratch.is_dir()
    assert cache.is_dir()
    assert stray_doc.is_file()


# --- Hook helpers -------------------------------------------------------------


def test_ensure_worktree_l3_dirs_reports_unbound_note_without_guessing(tmp_path):
    repo = make_git_repo(tmp_path / "repo")
    _add_origin(repo, "git@github.com:acme/ghost.git")

    result = ensure_worktree_l3_dirs(str(repo))
    assert result["bound"] is False
    assert "che worktree add" in result["note"]
    # No project was guessed into existence.
    assert list(get_workspaces_root().glob("*/worktrees/*")) == []


def test_ensure_worktree_l3_dirs_binds_repo_whose_origin_matches_a_project(tmp_path):
    repo = make_git_repo(tmp_path / "repo")
    _add_origin(repo, "git@github.com:acme/repo.git")
    init_project(str(repo), slug="acme")

    result = ensure_worktree_l3_dirs(str(repo))
    assert result["bound"] is True
    assert result["project"] == "acme"
    assert result["worktree"] == "repo"
    assert worktree_exists("acme", "repo")


def test_hook_git_worktree_add_binds_a_matching_project(tmp_path):
    repo = make_git_repo(tmp_path / "repo")
    _add_origin(repo, "git@github.com:acme/repo.git")
    init_project(str(repo), slug="acme")

    payload = {"toolName": "RunCommand", "toolArgs": {"command": f"cd /tmp && git worktree add {repo} feat/x"}}
    result = posttooluse_git_worktree(payload)
    assert result["decision"] == "allow"
    assert "AUTO" in result["additionalContext"]
    assert [w["name"] for w in list_worktrees("acme")] == ["repo"]


def test_list_worktrees_skips_a_non_conforming_dir_name(tmp_path):
    """A legacy `<repo>__<branch>` folder must not take the whole CLI down.

    Such a folder cannot be a worktree (`get_worktree_dir` refuses the name), but
    `list_projects` and `find_worktree_by_path` both iterate through
    `list_worktrees`, so raising on it made `che project list` die with a
    traceback for the entire machine and left every path lookup in the project
    unresolvable.
    """
    repo = make_git_repo(tmp_path / "repo")
    init_project(str(repo), slug="acme")
    add_worktree("acme", str(repo), "main")

    legacy = get_project_dir("acme") / "worktrees" / "repo__feat-something"
    legacy.mkdir(parents=True)
    (legacy / ".binding.json").write_text("{}")

    assert [w["name"] for w in list_worktrees("acme")] == ["main"]
    assert [p["worktrees"] for p in list_projects()] == [["main"]]
    assert [m["name"] for m in find_worktree_by_path(str(repo))] == ["main"]


def test_cleanup_worktree_l3_reports_the_bound_worktree(tmp_path):
    repo = make_git_repo(tmp_path / "repo")
    init_project(str(repo), slug="acme")
    add_worktree("acme", str(repo), "main")

    result = cleanup_worktree_l3(str(repo))
    assert result["found"] == [{"project": "acme", "worktree": "main"}]
