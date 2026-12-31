---
name: "che-iterate"
description: "Takes a follow-up prompt against a bound worktree or an open pull request — a change request or an analysis — and holds it to the SAME standard as a vertical slice. A code change runs inside a freshly printed mini-envelope through the che-developer TDD loop plus the 5-axis improvement round, landing as one commit confined to that envelope; an analysis-only prompt writes nothing and leaves git clean. NEVER merges and NEVER force-pushes."
---

# Che — Iterate (follow-up under slice standards)

> **SHARED REFERENCES (CANONICAL — do NOT duplicate the body here):**
> - Slice development standard (TDD loop + the 5-axis improvement round): `che-developer` skill §3.5
> - TASK ENVELOPE / blast-radius model: `che-act` skill
> - Bounded pre-review quality pass over an open PR: `che-last-pass` skill
> - Storage boundary and paths: `contracts/path-canonicity-che.md`

The problem this closes: after `/che-yolo` opens a PR, follow-up feedback ("fix this", "adjust that")
is applied ad-hoc, outside the slice loop — no TDD, no scope envelope, no improvement round. This skill
makes that feedback a first-class path **without inventing a lighter bar**: it reuses the exact rules a
slice already follows.

---

## §0 PURPOSE

Apply ONE follow-up prompt to the current worktree (or an open PR) under the slice standard. Never a
new pipeline, never a weaker rule — only the same envelope and the same loop a vertical slice uses.

---

## §1 INPUT & CLASSIFICATION

- **Prompt** (required) — plain language: what to change, or what to analyse.
- **Target** (optional) — the bound worktree (default) or `--pr=<URL>` (check the PR head out first).
- Classify the prompt, first match wins:
  - **CHANGE** — the increment is expected to move code ("rename X", "extract Y", "fix Z").
  - **ANALYSIS** — the increment is expected to produce findings only ("review this", "is X safe?").
  - Ambiguous → **ASK**. Never assume a change; a silent edit destroys the read-only promise.

---

## §2 THE MINI-ENVELOPE (before any edit)

For a CHANGE, print a mini-envelope — the same three columns the SM uses, bounded to this prompt:

- **CAN TOUCH** — the existing files the change may edit.
- **CAN CREATE** — the new files it may add.
- **CANNOT TOUCH** — everything else, plus any path outside the bound worktree root.

The envelope is a contract, not decoration: after the change, `git diff --name-only` must be a subset of
`CAN TOUCH ∪ CAN CREATE` and no path outside the worktree root may be modified. A file the change needs
but the envelope does not list → **STOP and re-print the envelope for approval**; never widen it silently.

---

## §3 CHANGE PATH (reuse — do not restate the standard here)

Hand the envelope to the `che-developer` slice loop **verbatim**: TDD (write the failing test first,
implement to green), then the §3.5 improvement round — the 5 named axes walked and stated (simplicity ·
clean code · blast radius · security · performance) — and the slice's tests re-run GREEN before the
increment advances. One prompt = one commit; the tests travel in the same commit.

---

## §4 ANALYSIS PATH (read-only)

Findings only: read the diff, the files, the PR. State the finding, its file/line and why it matters.
**Write no file and make no commit** — the run succeeds only when `git status --porcelain` is still
empty. An analysis that mutates the tree has broken its own contract.

---

## §5 HARD RULES

- **Same standard as a slice** — the `che-developer` TDD loop and §3.5 round, never a shortcut.
- **Envelope-bounded** — `git diff --name-only` stays inside CAN TOUCH ∪ CAN CREATE; nothing outside the
  bound worktree root moves.
- **Analysis is read-only** — a change-free prompt leaves `git status --porcelain` empty.
- **NEVER merges and NEVER force-pushes** — this prepares a change, it does not land one.
- **No artifact inside the worktree** — every report is written outside it (see §6).

---

## §6 OUTPUT

Resolve the storage env FIRST (without it `che output_path` falls back to a folder inside the Che repo):

```bash
eval "$(che compute_paths "$WORKTREE_ROOT" "$SESSION_ID" --cwd "$PWD")"
```

- A CHANGE → one conventional commit inside the envelope, plus a `che decision_append` entry
  `ITERATE_CHANGE` (prompt, envelope, files, commit sha).
- An ANALYSIS → the findings in the transcript, plus `che decision_append` `ITERATE_ANALYSIS`
  (prompt, files read, findings count) — no write.
- Any durable report goes to `CHE_WORKSPACE_SHARED` via `che output_path "report" "che-iterate" ...` —
  never inside the worktree.

---

## §7 WHAT IT IS NOT

- **Not `che-act`** (which plans and executes a whole SPEC) · **not `che-refactor`** (a technique
  catalogue, behaviour-preserving by definition) · **not `che-last-pass`** (a bounded pre-review pass
  over an open PR) · **not a licence to skip the slice standard**.
