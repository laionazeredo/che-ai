import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, List, Optional

from che_core.decisions_query import load_entries, matches_filters
from che_core.diagnostics import fail
from che_core.paths import compute_paths
from che_core.project_layout import append_line_atomic


def get_decisions_path(worktree_root: str, cwd_override: Optional[str] = None) -> Path:
    """Resolve ``decisions.log.jsonl`` for a bound worktree.

    Delegates to :func:`che_core.paths.compute_paths` so the decisions log lives in
    exactly the same tree as every other artifact of that worktree.

    Historically this module carried its own duplicate formula
    (``<root>/<workspace>/<worktree-slug>/.wt/``) that resolved the workspace from
    ``os.getcwd()``. The two formulas disagreed, so a worktree's decision history
    and its artifacts silently landed in different trees — the memory of a project
    never met itself.
    """
    if not worktree_root:
        fail("MISSING_WORKTREE_ROOT")

    paths = compute_paths(worktree_root, "decisions", cwd_override)
    return Path(paths["CHE_DECISIONS_PATH"])


def append_decision_jsonl(
    worktree_root: str,
    event_type: str,
    payload_s: str = "{}",
    ts_override: Optional[str] = None,
    session_id: Optional[str] = None,
    spec_id: Optional[str] = None,
) -> None:
    """Append one decision record to the worktree's ``decisions.log.jsonl``.

    Preconditions: ``worktree_root`` is bound and ``event_type`` is non-empty.
    Postcondition: the log grows by at most one complete, parseable JSONL line
    (duplicate suppression is best-effort and never rewrites existing content).
    """
    if not worktree_root:
        fail("MISSING_WORKTREE_ROOT")
    if not event_type:
        fail("MISSING_EVENT_TYPE")

    out_path = get_decisions_path(worktree_root)

    ts = ts_override or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    def parse_nullable(s):
        if s in ("null", "None", "", "NONE", None):
            return None
        return s

    try:
        payload = json.loads(payload_s)
        if not isinstance(payload, dict):
            payload = {"value": payload}
    except Exception:
        payload = {"raw": payload_s}

    entry = {
        "ts": ts,
        "event": event_type,
        "spec_id": parse_nullable(spec_id),
        "session_id": parse_nullable(session_id),
        "worktree_root": worktree_root,
        "data": payload,
        "_v": 1,
    }

    line = json.dumps(entry, ensure_ascii=False, sort_keys=True, separators=(",", ":"))

    # Best-effort duplicate suppression. This read is not transactional (two
    # writers can both miss and both append); a duplicate line is harmless because
    # the log is append-only and every consumer tolerates repeats.
    if out_path.exists():
        try:
            existing = out_path.read_bytes()
        except OSError:
            existing = b""
        if (line + "\n").encode() in existing:
            return

    try:
        append_line_atomic(out_path, line)
    except ValueError as exc:
        fail("APPEND_FAILED", target=str(out_path), detail=str(exc))


def _sha256(path: Path) -> str:
    """The content hash of a report, so a decision names an immutable revision."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolve_report_reference(worktree_root: str, report_path: str) -> Dict[str, Any]:
    """Describe a report as an immutable revision inside the bound worktree's storage.

    PRE: ``worktree_root`` is bound; ``report_path`` names a file.
    POST: returns ``{"path", "sha256", "bytes"}``. Raises ``DECISION_REPORT_NOT_FOUND``
    when the file is absent, or ``DECISION_REPORT_OTHER_PROJECT`` (A-2) when it resolves
    outside the worktree's storage — a decision never cites another project's report.
    """
    if not worktree_root:
        fail("MISSING_WORKTREE_ROOT")

    shared = Path(compute_paths(worktree_root, "decisions")["CHE_WORKSPACE_SHARED"]).resolve()

    candidate = Path(report_path).expanduser()
    if not candidate.is_absolute():
        candidate = Path.cwd() / candidate
    candidate = candidate.resolve()

    if not candidate.is_file():
        fail("DECISION_REPORT_NOT_FOUND", path=str(candidate))
    if candidate != shared and shared not in candidate.parents:
        fail("DECISION_REPORT_OTHER_PROJECT", path=str(candidate), root=str(shared))

    return {"path": str(candidate), "sha256": _sha256(candidate), "bytes": candidate.stat().st_size}


def bind_report_reference(worktree_root: str, payload_s: str, report_path: str) -> str:
    """Return the decision payload with a ``report`` revision (path + sha256) merged in.

    PRE: ``worktree_root`` is bound; ``payload_s`` is the caller's JSON payload.
    POST: returns a JSON object string carrying the caller's data plus
    ``report = {path, sha256, bytes}``; the boundary refusals of
    :func:`resolve_report_reference` propagate.
    """
    reference = resolve_report_reference(worktree_root, report_path)
    try:
        payload = json.loads(payload_s)
        if not isinstance(payload, dict):
            payload = {"value": payload}
    except Exception:
        payload = {"raw": payload_s}
    return json.dumps({**payload, "report": reference}, ensure_ascii=False, sort_keys=True)


def filter_decisions(
    worktree_root: str,
    spec: Optional[str] = None,
    event: Optional[str] = None,
    after: Optional[str] = None,
    before: Optional[str] = None,
    grep: Optional[str] = None,
    last: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """Read a worktree's decision history, newest first, narrowed by the given filters.

    PRE: ``worktree_root`` is bound.
    POST: returns the matching records as loaded (including ``data.report``); the
    transcript is never needed to read them back.
    """
    if not worktree_root:
        fail("MISSING_WORKTREE_ROOT")

    entries = load_entries(str(get_decisions_path(worktree_root)))
    filters = SimpleNamespace(spec=spec, event=event, after=after, before=before, grep=grep)
    matched = [entry for entry in entries if matches_filters(entry, filters)]
    matched.sort(key=lambda entry: str(entry.get("ts", "")), reverse=True)
    return matched[:last] if last is not None else matched
