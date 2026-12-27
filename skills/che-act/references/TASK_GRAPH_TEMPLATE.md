# TASK GRAPH TEMPLATE

> Resolve path via the `che` CLI: `eval "$(che compute_paths WORKTREE_ROOT SESSION_ID)"`. NEVER inside `<WORKTREE_ROOT>/.trae/*`.
> File location: `$CHE_WORKSPACE_SHARED/task_graph.md` (durable, shared across sessions for same worktree)
> Updated by Scrum Master as tasks progress through stages.
> Language: English.

---

# TASK GRAPH — `<task-id-slug>`

## Metadata

- **Created:** `<ISO datetime>`
- **Feature / Bug description (1 line):** `<English>`
- **Worktree:** `<absolute path>`
- **Source PRD / Spec:** `<link or path>`

## Summary counts

| Metric | Count |
|---|---|
| Total tasks | `N` |
| TODO | `N` |
| SCOPE_OK | `N` |
| QA_OK | `N` |
| DONE | `N` |
| BLOCKED | `N` |

## Task Table

| ID | Title | Depends on | Status | Domain | DONE criteria (testable) |
|----|-------|-----------|--------|--------|---------------------------|
| T1 | `<imperative title>` | - | TODO | engineering | `<1-2 sentences: what is "done" for this task>` |
| T2 | `<imperative title>` | T1 | TODO | ux | ... |
| T3 | `<imperative title>` | T2 | TODO | engineering | ... |

Statuses flow: `TODO` → `IN_PROGRESS` → `SCOPE_OK` → `QA_OK` → `DONE`.
Failure state: `BLOCKED:<reason short>`.

Domain enum (8 canonical slugs): `business` | `product` | `design` | `engineering` | `devops` | `copywriting` | `social` | `seo-analytics` (legacy aliases `ux`→`design`, `ops`/`operation`→`devops`, `dev`/`eng`→`engineering`). Default = `engineering`.

## Dependency Graph (visual)

```mermaid
graph TD
    T1["T1: <title> <br/> domain: engineering"] --> T2["T2: <title> <br/> domain: ux"]
    T2 --> T3["T3: <title> <br/> domain: engineering"]
```

## Kahn Wave Groups (parallel execution)

| Wave | Domains | Tasks | Can run in parallel? |
|------|---------|-------|----------------------|
| 0 | engineering | T1 | No (single) |
| 1 | ux | T2 | — |
| 2 | engineering | T3 | — |

## Legend — which agent owns each transition

| Transition | Owner | Checklists applied |
|---|---|---|
| TODO → IN_PROGRESS | SM | TASK ENVELOPE fully written; domain field set; handoff_output declared; blast radius approved |
| IN_PROGRESS → SCOPE_OK | SM | Developer pre-report vs envelope AC match |
| SCOPE_OK → QA_OK | QA | Build + Lint + Typecheck + Tests 0 failing |
| QA_OK → DONE | Compliance | Per-task LIGHT scan, 0 CRITICAL / HIGH + Domain gates if domain != engineering |
| Any → BLOCKED | SM | 2 consecutive fails without progress; pending user input |

---

## Append if / when BLOCKED occurs

```
### BLOCKED — T<N> — <date>
Blocked at stage: <scope/qa/compliance>
Iterations: <N> (>= 2)
Pending user input: <specific question>
```
