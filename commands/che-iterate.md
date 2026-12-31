---
description: "Applies a follow-up prompt — a change request or an analysis — to the CURRENT bound worktree or an open pull request, held to the SAME engineering standard as a vertical slice: a mini-envelope bounds the blast radius and che-developer runs its TDD loop plus the 5-axis improvement round. An analysis-only prompt writes nothing. NEVER merges."
arguments:
  - name: prompt
    description: "What to change or analyse, in plain language (e.g. \"rename the flag and update the docs\" or \"review the diff, do not change code\")."
    required: true
  - name: target
    description: "Optional target — --worktree=<abs path> (default: the bound worktree) or --pr=<PR URL> (checks out the PR head first)."
    required: false
---

IMMEDIATELY invoke **`che-iterate`** Skill.

Preflight (do NOT skip):
- Confirm the bound worktree via the Level 1 registry (§19) — never infer it from the CWD.
- `cd <worktree> && git status --porcelain` — record the starting state; HEAD before = `git rev-parse HEAD`.
- If `--pr=<URL>`: reject anything that is not a canonical GitHub PR URL
  (`^https://github\.com/[^/]+/[^/]+/pull/[0-9]+$`) and always pass it **quoted** (`"$URL"`) so shell
  metacharacters in the input cannot be parsed as command syntax. Check the PR head out **fork-aware** with
  `gh pr checkout "$URL"` — never a bare `headRefName`, which a same-named local branch from a fork PR can
  shadow. Then verify the checkout before touching code: `gh pr view "$URL" --json headRefOid --jq
  .headRefOid` must equal `git rev-parse HEAD`.

The prompt is either a **change** (code moves) or an **analysis** (code stays). Decide which from the
prompt; when it is ambiguous, ASK — never assume a change.

Output: the mini-envelope (CAN TOUCH / CAN CREATE / CANNOT TOUCH) printed before any edit, then either
the applied change under the `che-developer` slice standard — or the findings, with `git status` still
clean. A change that produces exactly one commit whose diff stays inside the envelope.
