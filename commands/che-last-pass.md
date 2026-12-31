---
description: "One final quality pass over an open pull request before it is handed to review: runs che-code-review and fixes every CRITICAL/HIGH finding, commits and pushes, checks security and performance, confirms the PR updated the documentation, declared its environment variables and considered observability, and refreshes the PR body to the latest state of what was implemented. NEVER merges and NEVER force-pushes."
arguments:
  - name: pr
    description: "The pull request URL to pass over (e.g. https://github.com/org/repo/pull/42)."
    required: true
  - name: worktree
    description: "Absolute path to the checked-out worktree for this PR's branch."
    required: true
---

IMMEDIATELY invoke **`che-last-pass`** Skill.

Preflight (do NOT skip):
- `gh auth status` OK; validate the PR URL is canonical GitHub
  (`^https://github\.com/[^/]+/[^/]+/pull/[0-9]+$`) and always pass it **quoted** (`"$URL"`) so shell
  metacharacters cannot be parsed as command syntax. Then fetch the PR identity:
  `gh pr view "$URL" --json number,headRefOid,state,headRefName,headRepositoryOwner`.
- Verify the supplied worktree IS the PR head **before any edit, commit or push**: its branch
  (`git -C <worktree> branch --show-current`) must equal the PR's `headRefName` and its remote must match
  the PR head repository. Mismatch → **STOP** — fixes would land on another branch while the target PR
  stays untouched. `git status --porcelain` must be clean or hold only the edits you mean to ship.
- Record `headRefOid` BEFORE the run — B-4 proves the pass advanced it to the SHA it produced, or that a
  clean review left it unchanged.

Output: CRITICAL/HIGH findings fixed, committed and pushed (or none found — a clean review passes with the
head unchanged) · security and performance verdicts · documentation, env-declaration and observability
confirmations · a PR body refreshed to the latest increment.
State stays OPEN throughout — this pass prepares review, it never lands the change.
