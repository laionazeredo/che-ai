---
description: "YOLO end-to-end, two entry points: an Approved SPEC, or a che-context dossier (YOLO generates the SPEC with defaults, creates the worktree and approves it). Then every slice → DRAFT PR → manual test plan → evidence (images via gh --attach, text inline) → bounded post-PR review loop → mark ready. Stops on any gate block."
arguments:
  - name: spec
    description: "Path to the Approved SPEC .md (Mode A). Optional: discovered when omitted."
    required: false
  - name: context
    description: "Path to a che-context dossier .md (Mode B). When given, YOLO generates the SPEC with defaults and creates the worktree."
    required: false
  - name: worktree
    description: "Absolute worktree path (Mode A). REQUIRED in Mode A; created by the skill in Mode B."
    required: false
  - name: project
    description: "Target project slug (L2). REQUIRED. If missing, ASK."
    required: true
  - name: slug
    description: "Task slug identifier. Ex: feat-stripe-connect."
    required: false
  - name: qa
    description: "QA gate profile: minimal | normal | full. Default: minimal."
    required: false
  - name: max-slices
    description: "Abort if the task graph has more than N slices. Default: 8."
    required: false
---

IMMEDIATELY invoke the **`che-yolo`** Skill.

Preflight:
1. Resolve the **entry mode**: `context=<path>` with no `spec=` → **Mode B**; otherwise **Mode A**.
2. Mode A: worktree and project required — if either is missing → ASK first. Never infer from the current directory. **Approved SPEC is mandatory.** Missing, Draft or failing `che spec validate` → STOP and offer `/che-spec`. In Mode A YOLO never approves a spec on the user's behalf.
3. Mode B: project slug required (ASK if missing); the skill generates the SPEC from the dossier with all defaults, creates the worktree with `che worktree add`, and approves it as `YOLO_SPEC_AUTOGEN` — the entry instruction *is* the approval.
4. `gh auth status` must be OK, and `gh pr comment --help` must list `--attach` (gh ≥ 2.99.0) — else STOP and ask the user to upgrade `gh`.
5. State in one short block what will run unattended and which gates still block (scope, review, compliance, QA, domain). Then start.
6. Skill runs: (Mode B: generate + approve SPEC → create worktree) → `che-act` (REVIEW_MODE=FINAL) → manual test plan gate → `che-ship` (also posts the publishable-SPEC comment) → `che-manual-test-executor` → PR evidence comment (images via `gh pr comment --attach`, text inline) → post-PR code-review fix loop (≤5 iterations) → `gh pr checks` green → `gh pr ready` → final report. Never merges.
