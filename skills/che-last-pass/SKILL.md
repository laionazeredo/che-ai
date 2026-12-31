---
name: "che-last-pass"
description: "A single, bounded quality pass over an open pull request before a human reviews it. Runs che-code-review and fixes every CRITICAL/HIGH finding then commits and pushes, assesses security and performance, confirms the PR updated the documentation for the increment and considered observability, and refreshes the PR body to the latest implemented state. NEVER merges and NEVER force-pushes."
---

# Che — Last Pass (bounded pre-review quality pass)

> **SHARED REFERENCES (CANONICAL — do NOT duplicate the body here):**
> - Review engine and severities: `che-code-review` skill
> - Doc-updated and env-var-declared checks: `che-scope-checker` skill (CHECK 3, CHECK 4)
> - Ship gates and PR-body construction: `che-ship` skill
> - Follow-up changes under slice standards: `che-iterate` skill
> - Storage boundary and paths: `contracts/path-canonicity-che.md`

The problem this closes: a PR can be green and still reach a reviewer with open CRITICAL bugs, an
unverified security or performance surface, stale docs, silent observability gaps and a body that
describes a version of the change that no longer exists. This skill removes those five gaps in one
bounded pass, then hands a clean PR to the human.

---

## §0 PURPOSE

Run ONE pre-review pass over an open PR: fix what blocks, confirm the three cross-cutting concerns
(docs, observability, env), and make the body tell the truth about the current head. Not a full
re-implementation, not a merge — a bounded, repeatable cleanup.

---

## §1 INPUT & PREFLIGHT

- **PR URL** (required) and the **worktree** on its head branch (required).
- `gh pr view <URL> --json number,headRefOid,state,body` → record `headRefOid` and `body` BEFORE the run
  (B-4 and B-5 both assert against these).
- Run on an OPEN PR only. A merged or closed PR → **STOP**.

---

## §2 STEP 1 — Review and fix (CRITICAL/HIGH)

Invoke the `che-code-review` skill in **Mode A (PR URL)**. Fix **every** CRITICAL and HIGH finding,
commit with a conventional type, and `push` to the PR branch. Medium/Low are reported but do not block
the pass. The proof the step ran is mechanical: `gh pr view <URL> --json headRefOid` returns a SHA
different from the one read before the run.

Do not lower the threshold to escape a finding and do not dismiss one to finish faster — an unfixed
CRITICAL stays a CRITICAL.

---

## §3 STEP 2 — Security and performance

- **Security** — walk the diff for a newly opened hole: unvalidated input at a boundary, secret or PII
  in a log, injection, missing authorisation. Any such finding is treated at the same severity the review
  gives it.
- **Performance** — walk the diff for a regression on a hot path: extra I/O, an N+1, needless work in a
  loop. State the verdict (regression found / none) explicitly.

---

## §4 STEP 3 — Documentation for the increment

Confirm the PR updated the documentation the increment touches — README/AGENTS/runbooks, the API
reference, the changelog, wherever the repository's convention puts it. This reuses `che-scope-checker`
CHECK 3; it never re-implements it. Missing doc → add it and commit.

---

## §5 STEP 4 — Observability considered

Confirm the increment **considered observability**: a new code path has a log line at the right level,
changed behaviour updated the existing log rather than leaving it lying, and a failure a human must act
on is visible. A silent increment → add the minimal log line and commit. State the verdict either way.

---

## §6 STEP 5 — Refresh the PR body

Read the current body (`gh pr view <URL> --json body`) and rewrite it to the **latest** implemented
state, following the `che-ship` body contract (acronyms expanded, one bullet = one change and its why,
risks explain consequences). Write it back with `gh pr edit <URL> --body-file <file>`. The reviewer must
read the head, not a stale snapshot.

---

## §7 HARD RULES

- **NEVER merges** — the pass prepares review, it does not land the change; the PR state stays `OPEN`.
- **NEVER force-pushes** — no `--force`/`--force-with-lease`; fixes are additive commits.
- **Fix CRITICAL/HIGH only** — Medium/Low are reported, never a reason to rewrite the PR.
- **Bounded** — one pass: review+fix, security, performance, docs, observability, body. Not a second
  implementation.
- **No artifact inside the worktree** — every report is written outside it (see §8).

---

## §8 OUTPUT

Resolve the storage env FIRST (without it `che output_path` falls back to a folder inside the Che repo):

```bash
eval "$(che compute_paths "$WORKTREE_ROOT" "$SESSION_ID" --cwd "$PWD")"
```

- A report under `CHE_WORKSPACE_SHARED` via `che output_path "report" "che-last-pass" ...`.
- A `che decision_append` entry `LAST_PASS` (pr, head_before, head_after, critical, high, pushed).
- The transcript ends with the new head SHA and the updated PR-body confirmation.
