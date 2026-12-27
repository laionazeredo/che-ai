import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Optional

from che_core.diagnostics import fail
from che_core.project_layout import (
    DOMAIN_SLUGS,
    PROJECT_DOCS,
    assert_no_cwd_dependency,
    get_db_dir,
    get_domain_dir,
    get_project_dir,
    get_roles_dir,
    get_state_dir,
    get_state_registry_path,
    get_worktree_dir,
    validate_slug,
)
from che_core.worktrees import find_worktree_by_path

# Maps an output "type" to the subfolder inside the storage root where the
# artifact must live. Single source of truth for every Che write.
_OUTPUT_SUBFOLDERS = {
    "report": "reports",
    "review": "reviews",
    "qa": "qa/evidence",
    "spec": "specs",
    "design": "design",
    "task": "tasks",
    "explain": "explanations",
    "pr_comments": "pr_comments",
    "merge_audit": "merge_audits",
    "execution": "execution",
    "graph": "graph",
    "debugger": "debugger",
    "architecture": "architecture",
    "adr": "architecture",
    # The TYPE key stays `gh_stack` because every skill passes that literal to
    # `che output_path`; only the folder is renamed, to describe the artifact
    # (a plan for stacked PRs) rather than the CLI tool that consumes it.
    "gh_stack": "pr_plans",
    "other": "other",
}


def resolve_che_home() -> Path:
    """Resolve the canonical Che source-of-truth root directory (where pyproject.toml,
    domains/, skills/, che_core/ and adapters/ live).

    Resolution order (intentionally stable, no breaking changes for legacy installs):

      1. $CHE_HOME env var — explicit user override wins unconditionally.
      2. $HOME/.che-ai — the canonical default path (Sep 2026 rebrand, project has its
         own home on the user machine instead of living inside an IDE agent folder).
      3. $HOME/.trae — LEGACY fallback (before Sep 2026 the project lived inside the
         Trae IDE home). Only used if the path actually contains a valid Che checkout
         (has CHE_RULES.md); prevents breakage for long-running existing installations.
      4. Fallback final: $HOME/.che-ai (the installer will create it on next run).

    This function is the SINGLE SOURCE OF TRUTH for this fallback cascade; every hook,
    skill, contract and script MUST call it instead of hard-coding any of the paths
    above inline. (DRY + blast radius 1 when we rename this folder again in 2027.)
    """
    home_dir = Path(os.path.expanduser("~"))

    # 1. Explicit env override
    value = os.environ.get("CHE_HOME")
    if value:
        return Path(value).expanduser().resolve()

    new_default = home_dir / ".che-ai"
    legacy_path = home_dir / ".trae"

    # 2. New default (preferred if we already migrated or it is a fresh install)
    if new_default.exists():
        return new_default

    # 3. Legacy fallback, but ONLY if it's a real Che checkout (not an empty folder
    # or the real Trae IDE config that happened to share the directory name before
    # the rebrand split.)
    if legacy_path.exists() and (legacy_path / "CHE_RULES.md").is_file():
        return legacy_path

    # 4. Final: new default. Installer will materialize it on next run.
    return new_default


def _slugify(text: str) -> str:
    """Equivalent to the bash che_slug_safe logic"""
    if not text:
        return ""
    # Space -> single dash
    safe = text.replace(" ", "-")
    # Slash -> double dash
    safe = safe.replace("/", "--")
    # Only allow a-z, 0-9, ., _, -
    safe = re.sub(r"[^a-zA-Z0-9_-]", "--", safe)
    safe = re.sub(r"--+", "--", safe)
    safe = re.sub(r"-+", "-", safe)
    # Re-apply the double dash logic for branches if it got collapsed
    safe = safe.replace("-main", "--main").replace("-feat-", "--feat-").replace("-fix-", "--fix-")
    safe = safe.strip("-")
    return safe


def get_che_home() -> Path:
    """Resolve the Che home using the canonical cascade.

    Precedence: $CHE_HOME -> $HOME/.che-ai (new default)
    -> $HOME/.trae (legacy, only while it still holds CHE_RULES.md)
    -> $HOME/.che-ai.
    """
    env_home = os.environ.get("CHE_HOME")
    if env_home:
        return Path(env_home).resolve()

    new_default = Path.home() / ".che-ai"
    if new_default.is_dir():
        return new_default.resolve()

    legacy_default = Path.home() / ".trae"
    if (legacy_default / "CHE_RULES.md").is_file():
        return legacy_default.resolve()

    return new_default.resolve()


def compute_paths(
    worktree_root: str,
    session_id: str,
    cwd_override: Optional[str] = None,
    *,
    project_slug: Optional[str] = None,
    worktree_name: Optional[str] = None,
) -> Dict[str, str]:
    """Resolve every Che storage path for a bound worktree (flat layout).

    Resolution is **argument-driven only**. ``cwd_override`` is accepted for
    backward compatibility with existing skills but is deliberately NOT used to
    guess the project: historically that guess (a scan of ``os.getcwd()`` over
    candidate workspaces) silently selected the wrong workspace and split
    ``decisions.log.jsonl`` away from the artifacts of the same worktree.

    Preconditions:
      - ``worktree_root`` is a non-empty absolute path.
      - Either (``project_slug`` + ``worktree_name``) are given, or the path is
        already bound via ``che worktree add``.

    Postcondition: returns the variable map. Exits 2 on a bad argument and 3 with
    an actionable message when the path is not bound yet.
    """
    if not worktree_root:
        fail("MISSING_WORKTREE_ROOT")

    wt_root = Path(worktree_root).expanduser().resolve()
    assert_no_cwd_dependency(wt_root)

    if project_slug and worktree_name:
        resolved_project = project_slug
        resolved_worktree = worktree_name
    else:
        matches = find_worktree_by_path(str(wt_root))
        if not matches:
            fail("UNBOUND_WORKTREE", path=str(wt_root))
        resolved_project = matches[0]["project"]
        resolved_worktree = matches[0]["name"]

    validate_slug(resolved_project, label="project_slug")
    validate_slug(resolved_worktree, label="worktree_name")

    project_dir = get_project_dir(resolved_project)
    worktree_dir = get_worktree_dir(resolved_project, resolved_worktree)
    session_dir = project_dir / ".sessions" / (session_id or "unbound-session")

    paths = {
        # Canonical (Sep 2026 flat layout)
        "CHE_PROJECT_SLUG": resolved_project,
        "CHE_WORKTREE_NAME": resolved_worktree,
        "CHE_PROJECT_DIR": str(project_dir),
        "CHE_WORKTREE_DIR": str(worktree_dir),
        "CHE_STATE_DIR": str(get_state_dir()),
        "CHE_DB_DIR": str(get_db_dir(resolved_project)),
        "CHE_ROLES_DIR": str(get_roles_dir(resolved_project)),
        "CHE_DECISIONS_PATH": str(worktree_dir / "decisions.log.jsonl"),
        "CHE_SESSION_DIR": str(session_dir),
        "CHE_REGISTRY_PATH": str(get_state_registry_path()),
        # Deprecated aliases — kept so existing skills/hooks keep resolving while
        # the L1 "workspace" concept is retired. CHE_WORKSPACE_* now maps onto the
        # project, and the shared tactical area is the worktree folder itself.
        "CHE_WORKSPACE_NAME": resolved_project,
        "CHE_WORKSPACE_DIR": str(project_dir),
        "CHE_WORKSPACE_SHARED": str(worktree_dir),
        "CHE_WORKTREE_SLUG": resolved_worktree,
        "CHE_PROJECT_GRAPH_DIR": str(project_dir / "graphify"),
        "CHE_PROJECT_REGISTRY": str(project_dir / "registry.jsonl"),
        "CHE_LEVEL2_BINDING": str(session_dir / "binding.md"),
    }

    for key, filename in PROJECT_DOCS.items():
        paths[key] = str(project_dir / filename)

    for slug in DOMAIN_SLUGS:
        paths[f"CHE_DOMAIN_{slug.upper().replace('-', '_')}_DIR"] = str(get_domain_dir(resolved_project, slug))

    # Storage-boundary contract: never write Che state into the user repository.
    assert_outside_worktree(project_dir, str(wt_root), "CHE_PROJECT_DIR")
    assert_outside_worktree(worktree_dir, str(wt_root), "CHE_WORKTREE_DIR")
    assert_outside_worktree(session_dir, str(wt_root), "CHE_SESSION_DIR")

    return paths


def ensure_session_dirs(
    worktree_root: str,
    session_id: str,
    cwd_override: Optional[str] = None,
    *,
    project_slug: Optional[str] = None,
    worktree_name: Optional[str] = None,
) -> Dict[str, str]:
    """Materialise the two roots a Che session needs (flat layout).

    Creates the project root plus the bound worktree's folder and the ephemeral
    session folder. The session folder lives under ``<project>/.sessions/<id>/`` —
    outside the worktree folder on purpose, so one worktree stays reusable across
    sessions instead of accumulating one ``sessions/`` subtree per run.

    The skeleton is LAZY: the 8 domain folders, ``worktrees/``, ``_db/`` and
    ``roles/`` are not pre-created. ``output_path`` makes the parent of every
    artifact at write time, and ``_db/`` appears on first database write
    (``ensure_db_dir``), so pre-creating them only littered the tree with empty
    directories.
    """
    from che_core.worktrees import ensure_project_skeleton

    paths = compute_paths(
        worktree_root,
        session_id,
        cwd_override,
        project_slug=project_slug,
        worktree_name=worktree_name,
    )

    ensure_project_skeleton(paths["CHE_PROJECT_SLUG"])

    Path(paths["CHE_WORKTREE_DIR"]).mkdir(parents=True, exist_ok=True)
    Path(paths["CHE_SESSION_DIR"]).mkdir(parents=True, exist_ok=True)

    registry_file = Path(paths["CHE_PROJECT_REGISTRY"])
    registry_file.parent.mkdir(parents=True, exist_ok=True)
    if not registry_file.exists():
        registry_file.touch()

    return paths


def assert_outside_worktree(candidate_path, worktree_root, label: str = "path") -> None:
    """Hard-stop guard: refuse any candidate path that falls inside the user worktree.

    Che artifacts (decisions.log, task graphs, specs, QA reports, ...) must NEVER
    live inside the user repository, otherwise they get accidentally committed.
    Everything Che writes must go through the storage roots resolved by
    :func:`compute_paths` (``$CHE_WORKSPACE_SHARED`` / ``$CHE_SESSION_DIR``).

    Preconditions (silently satisfied, matching the legacy bash contract):
      - empty ``candidate_path`` or ``worktree_root`` -> no-op and return.

    Postcondition: returns ``None`` when the path is safely outside; otherwise
    prints the violation report to stderr and exits with code 99.
    """
    if not candidate_path or not worktree_root:
        return

    wt_root = Path(worktree_root).expanduser().resolve()
    candidate = Path(candidate_path).expanduser()
    if not candidate.is_absolute():
        candidate = Path.cwd() / candidate
    candidate = candidate.resolve()

    wt_str = str(wt_root).rstrip("/")
    cand_str = str(candidate)

    if cand_str == wt_str or cand_str.startswith(wt_str + "/"):
        # Loud on purpose: a Che artifact landing inside the user repository causes
        # accidental commits of decisions.log, task_graph, manual_test_plan, spec_*.md,
        # etc. into PRs. The spec's hint carries the fix.
        fail(
            "STORAGE_BOUNDARY_VIOLATION",
            label=label,
            path=cand_str,
            worktree_root=wt_str,
        )


def output_path(
    type: str,
    slug: str,
    related_id: str,
    scope: str,
    ext: str,
    suffix: str = "",
    worktree_root: Optional[str] = None,
    root: Optional[str] = None,
) -> str:
    """Resolve the canonical path for a Che artifact and create its parent directory.

    Single source of truth for every Che write (replaces the legacy
    ``che_output_path`` bash helper). Guarantees the target lives in the storage
    roots resolved by :func:`compute_paths`, never inside the user worktree.

    Preconditions:
      - ``type``, ``slug`` and ``ext`` are non-empty.
      - ``scope`` is either ``"session"`` or ``"workspace"``.
      - ``root``, when given, is an already-resolved storage root (a CLI caller that
        holds ``compute_paths`` output and must not depend on the process env).

    Returns the absolute target path (parent directory created on disk).
    """
    if not type:
        fail("MISSING_ARTIFACT_ARGUMENT", helper="che_output_path", argument="type")
    if not slug:
        fail("MISSING_ARTIFACT_ARGUMENT", helper="che_output_path", argument="slug")
    if not ext:
        fail("MISSING_ARTIFACT_ARGUMENT", helper="che_output_path", argument="ext")
    if scope not in ("session", "workspace"):
        fail("INVALID_ARTIFACT_SCOPE", helper="che_output_path", scope=scope)

    subfolder = _OUTPUT_SUBFOLDERS.get(type, type)

    if root:
        root_dir = root
    elif scope == "session":
        root_dir = os.environ.get("CHE_SESSION_DIR")
        if not root_dir:
            root_dir = str(get_state_dir() / "fallback" / "session")
    else:
        root_dir = os.environ.get("CHE_WORKSPACE_SHARED")
        if not root_dir:
            root_dir = str(get_state_dir() / "fallback" / "workspace")

    parent_dir = Path(root_dir) / subfolder
    if related_id:
        parent_dir = parent_dir / related_id

    ts_prefix = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    filename = f"{ts_prefix}-{slug}"
    if suffix:
        filename = f"{filename}_{suffix}"
    filename = f"{filename}.{ext}"

    parent_dir.mkdir(parents=True, exist_ok=True)
    final_path = parent_dir / filename

    wt = worktree_root or os.environ.get("WORKTREE_ROOT") or ""
    assert_outside_worktree(str(final_path), wt, f"che_output_path: type={type} related={related_id} scope={scope}")

    return str(final_path)


def write_file_atomic(target, content: bytes, worktree_root: Optional[str] = None) -> str:
    """Atomically write ``content`` to ``target`` (replaces ``che_write_file_atomic``).

    Writes to a sibling ``<target>.tmp.<pid>`` then renames it over the target, so
    readers never observe a partially written artifact. Refuses targets that fall
    inside the user worktree.
    """
    if not target:
        fail("MISSING_ARTIFACT_ARGUMENT", helper="che_write_file_atomic", argument="target")

    target_path = Path(target).expanduser()
    target_path.parent.mkdir(parents=True, exist_ok=True)

    wt = worktree_root or os.environ.get("WORKTREE_ROOT") or ""
    assert_outside_worktree(str(target_path), wt, f"atomic_write: {target_path}")

    tmp_path = target_path.with_name(f"{target_path.name}.tmp.{os.getpid()}")
    tmp_path.write_bytes(content)
    os.replace(tmp_path, target_path)
    return str(target_path)
