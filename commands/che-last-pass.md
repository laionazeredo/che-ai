---
description: "One final quality pass over an open pull request before it is handed to review: runs che-code-review and fixes every CRITICAL/HIGH finding, commits and pushes, checks security and performance, confirms the PR updated the documentation and considered observability, and refreshes the PR body to the latest state of what was implemented. NEVER merges and NEVER force-pushes."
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
- `gh auth status` OK; the PR URL is reachable (`gh pr view <URL> --json number,headRefOid,state`).
- The worktree is on the PR's head branch and `git status --porcelain` is understood (clean or the
  pending edits are the ones you mean to ship).
- Record `headRefOid` BEFORE the run — B-4 proves the pass advanced it.

Output: CRITICAL/HIGH findings fixed, committed and pushed (head SHA moved) · security and performance
verdicts · documentation and observability confirmations · a PR body refreshed to the latest increment.
State stays OPEN throughout — this pass prepares review, it never lands the change.
