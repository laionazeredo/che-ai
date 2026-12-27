---
name: "che-brain"
description: "Own the project's brain: a two-speed memory that captures raw material (meeting notes, pasted docs, open questions) into notes/ and distils it into the durable glossary.md (vocabulary) and <domain>/conventions.md (observed practice). Capture is frictionless; distillation is a previewed dry-run diff gated by keep/alter/revert before every write. Invoked at phase boundaries by che-architect, che-archeology, che-spec and che-act, or standalone via /che-brain."
---

# Che Brain — capture raw material, distil it into vocabulary + per-domain conventions

> **SHARED REFERENCES (CANONICAL — DO NOT DUPLICATE body here):**
> - Engineering contracts (precedence 1-18, DbC, Simplicity Bias): `engineering-contracts` skill
> - Path resolution + storage contract: `che` CLI — `eval "$(che compute_paths "$WORKTREE_ROOT" "$SESSION_ID" --cwd "$PWD")"`
> - Domain rulebooks (human playbooks): `domains/<domain>/profile.md` + `domains/<domain>/playbook.md`
> - CLI surface: `che capabilities --json --command "brain apply"`

## §0 PURPOSE

The brain is the shared, project-scoped memory that every session reads on onboarding. Che already
keeps **structural** knowledge (`project_profile.md`, `architecture.md`) and **strategic** knowledge
(`roadmap.md`, `product_context.md`). The brain owns the rest — the **vocabulary**, the **conventions
people already follow**, and (new) the **raw material that precedes both**. Three artifact families,
all under the project folder, never inside a user worktree:

| Artifact | Path | Scope | Written by |
|---|---|---|---|
| Notes (raw capture) | `~/.che-workspaces/<slug>/notes/*.md` | one file per note | `che brain capture` |
| Glossary | `~/.che-workspaces/<slug>/glossary.md` | one per project | `che brain apply` |
| Conventions | `~/.che-workspaces/<slug>/<domain>/conventions.md` | one per domain | `che brain apply` |

Two speeds: **capture** is frictionless (drop the prose — no schema), **distil** is deliberate (turn
notes into terms and conventions through a gated, previewed diff).

## §1 WHEN IT RUNS (phase boundaries)

- **Bootstrap (learning):** `che-architect` and `che-archeology` — seed the domains in play from observed evidence.
- **Consume + propose:** `che-spec` (planning) and `che-act` (execution) — load the relevant domain's
  conventions, apply them, and propose additions when the work reveals or contradicts one.
- **Standalone:** `/che-brain` for an explicit capture or a distillation pass.

## §2 PREFLIGHT

1. **Project slug is mandatory.** It is never inferred from the working directory. If the user did not
   supply one, ASK for it. No worktree binding is required — the brain is project-scoped.
2. Confirm the project exists: `che brain show --project <slug>` fails with `UNKNOWN_PROJECT` when it
   does not.

## §3 THE VERBS

```bash
che brain capture --project <slug> --kind meeting --title "Kickoff" --source 2026-01-05 --text "..."   # raw in
che brain capture --project <slug> --kind doc --file ./brief.md                    # or --file, or stdin via -
che brain show    --project <slug> [--domain <domain>]                              # inventory + notes + open questions
che brain ask     --project <slug> --query "billing"                                # search the whole brain
che brain scaffold --project <slug> --domain <domain>                               # write the 11-section skeleton (idempotent)
che brain apply   --project <slug> --ops <json|@file|->                              # preview a change set (dry-run default)
che brain apply   --project <slug> --ops @ops.json --note <file> --no-dry-run --confirm   # write it + mark the source note distilled
```

`--kind` is one of `meeting | doc | question | note`. `note` is the neutral default.

## §4 CAPTURE ROUTINE (raw in, no schema)

When the user pastes meeting notes, a document, a decision or an open question, **capture it** rather
than paraphrasing it into a term right away:

1. Pick the honest `--kind` (`meeting`, `doc`, `question`, `note`) and a short `--title`.
2. Run `che brain capture` with the raw text (`--text`, `--file`, or stdin). Che timestamps and files it
   under `notes/` with `status: raw`.
3. Do **not** edit `notes/` by hand and do **not** pre-distil on capture — capture is a faithful copy.

Captured notes are **not** auto-read by other sessions; they surface through `che brain show` and
`che brain ask`. Only distilled output (glossary + conventions) becomes shared context.

## §5 DISTIL ROUTINE (notes → terms + conventions)

At a natural boundary, turn raw notes into durable brain content:

1. Read the raw material: `che brain show --project <slug>` then open the note(s) you mean to distil.
2. Read the repository, not your assumptions, before writing a convention (the evidence list in §5 of
   the older routine still applies: git history, PR titles, linters, CI, ticket conventions, tokens).
3. Build a change set (§6) and **preview it** (§7). The operations JSON is written by *you*, the agent —
   never ask the user to hand-author JSON.
4. On **keep**, apply with `--no-dry-run --confirm` and pass `--note <file>` so the source note flips to
   `status: distilled`. A note with several ideas may be distilled in more than one pass.

## §6 CHANGE SETS (ops)

`--ops` accepts inline JSON, `@path/to/file.json`, or `-` for stdin. A change set is an object with
`glossary` and/or `conventions` lists. Glossary ops: `insert` | `update` | `delete` (term identity is
case-insensitive). Conventions ops: `update_topic` | `insert_topic` (identified by topic title).

Every operation is validated against the current documents **before anything is written**: inserting an
existing term/topic, or updating/deleting a missing one, fails with `BRAIN_CONFLICT` and leaves the file
untouched. A malformed change set or a missing note fails with `BRAIN_INPUT_INVALID`.

## §7 THE GATE (non-negotiable)

1. Build the change set and **preview it** — `che brain apply` (dry-run) prints a unified diff and writes nothing.
2. **Show that diff to the user** and ask **keep / alter / revert**.
   - **keep** → re-run with `--no-dry-run --confirm` (add `--note <file>` to mark the source distilled).
   - **alter** → edit the ops and re-preview.
   - **revert** → stop; nothing was written.
3. After a successful apply, record it on the audit trail:
   `che decision_append <worktree> "BRAIN" "<op> <target>"`. The CLI writes the document; the skill owns
   the decision log, because it is the layer that has the bound worktree.
4. NEVER hand-edit `glossary.md` or `conventions.md` — every write goes through `che brain apply`.
5. If there is no brain yet and nothing new to record, this step is a **no-op**: skip it silently.

## §8 NON-GOALS

- No database or RAG index of conventions; no continuous background inference (phase boundaries only);
  no per-worktree glossary; no web UI; no translation of the documents; no CI enforcement — the brain is
  **consumed by the agent**, not imposed by a machine gate. Raw notes are a capture area, not a second
  source of truth: only distilled content is shared.
