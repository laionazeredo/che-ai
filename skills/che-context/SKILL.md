---
name: "che-context"
description: "Context Dossier for a ticket or brief, produced BEFORE a SPEC. Investigates the ticket and its comments (Linear/ClickUp/GitHub via MCP), the repository (code, docs, ADRs, env), the project context artefacts (project_profile, architecture, product_context, roadmap, glossary/conventions) and past decisions, then writes ONE durable dossier: what is being asked, expected outcome, where to work (candidate files + blast radius), constraints, dependencies and prior art, risks, and open questions with severity. Returns CONTEXT_PATH / READINESS / BLOCKERS so /che-spec can consume it as input source E without re-asking. Default = concise; --deep adds diagrams and a module walkthrough. NOT a gate, NEVER writes a SPEC, never a verdict, never changes code."
---

# Che — Context Dossier (ticket contextualisation)

> **SHARED REFERENCES (CANONICAL — do NOT duplicate the body here):**
> - Storage boundary + path canonicity: `contracts/path-canonicity-che.md`
> - Evidence labelling (`[verified: E<n>]` / `[inference]` / `[unknown]`) and chat verbosity: `engineering-contracts` §0, §18
> - Evidence hierarchy + question contract (id, severity, options, recommended, default_if_unanswered): `che-interrogate` §2 and §4
> - Worktree session binding (1 session = 1 worktree): `engineering-contracts` §19
> - Ticket retrieval tooling: `project-management-expert` skill + `mcp_flockr-linear` / `mcp_laion-clickup` / `mcp_github`

## §0 Boundary vs the neighbours (DO NOT overlap)

| Concern | `che-explain` | `che-interrogate` | `che-spec` | **`che-context` (this skill)** |
| --- | --- | --- | --- | --- |
| Question answered | "What is this about?" | "Can planning start at all?" | "What exactly will we build?" | "What am I walking into, and what do I need before specifying?" |
| When | any time | inside spec/act, never standalone | planning | **before** `/che-spec` |
| Output | explanation + diagrams (ephemeral, session) | questions only | SPEC (durable, workspace) | **dossier (durable, workspace)** |
| Gate | no | yes, blocking | approval gate | **no — advisory readiness only** |
| Verdict | never | yes (severity) | no | **never** |

Reuse rule: ticket collection follows `che-explain` §1.B; evidence ranking and question shape follow `che-interrogate` §2/§4. This skill adds only what neither produces: blast radius, constraints, dependencies, risks and a durable handoff.

## §1 Preflight (before any write)

```bash
command -v che >/dev/null 2>&1 || { echo "❌ FATAL: 'che' CLI not found on PATH. exit 98"; exit 98; }
SESSION_ID="${CHE_SESSION_ID:-${HARNESS_SESSION_ID:-fallback-context-session}}"
eval "$(che compute_paths "$WORKTREE_ROOT" "$SESSION_ID" --cwd "$PWD")"
che ensure_dirs "$WORKTREE_ROOT" "$SESSION_ID" --cwd "$PWD"
```

A dossier without a repository is fiction: if no worktree is bound for this session, **STOP and ask** for the absolute path, then perform the §19 binding. Never guess. Every write goes through `che output_path` (see §6).

## §2 Input resolution (first match wins)

| Input | Mode | Action |
| --- | --- | --- |
| Ticket URL or bare key (`FLO-123`, `I65-…`, GitHub issue) | **A** | Retrieve via the matching MCP tool. If it returns nothing usable → ask for the text inline; never invent scope from a key |
| Free-text brief, 2–5 sentences | **B** | Accept as-is; still run §3 against the repo |
| Path to a PRD / design doc / RFC | **C** | Read it, then run §3 |
| **Several tickets together** | **D** | Retrieve all of them; treat cross-ticket contradictions as one finding (§4.7) |

Normalise several sources into one acceptance contract before judging coherence — run
`che increment sources '<json>'`: it folds provider inputs (ticket + Markdown) into one contract, keeps
`provider`/`version`/`authority` on every criterion, lists the conflicts, and leaves a denied source
`excluded` rather than substituted.

`--deep` is a rendering flag, never a separate flow.

## §3 Investigation pipeline (fixed order — stop when the section is answered)

| # | Source | How | What to extract |
| --- | --- | --- | --- |
| 1 | **Ticket + comments** | MCP: issue body, ACs, status, labels, linked issues/PRs, attachments | The literal ask, acceptance criteria, decisions already taken in comments, who owns it |
| 2 | **Project context** | `project_profile.md`, `architecture.md`, `product_context.md`, `roadmap.md` (Level 1.5 registry); `che knowledge show --project <slug>` | Stack, module map, domain glossary, conventions, roadmap phase this belongs to |
| 3 | **Repo docs** | `README`, `docs/`, ADRs, `CONTRIBUTING`, `.env.example` | Documented constraints, naming and review rules, env-var contract |
| 4 | **Code reality** | `che-graph query` when an index exists, else `Grep`/`Glob` | Does it already exist (reuse over create)? Entry points, tests, migrations, config touched |
| 5 | **Past decisions** | `decisions.log.jsonl` (`che search --scope=decisions`) + `docs/decisions.md` | Anything that forbids or pre-shapes the obvious solution |
| 6 | **Blast radius estimate** | Cross-check 4 against the ticket | ≤10 candidate files, modules, tests, migrations, env vars — each with a path |

Every claim carries its label. A claim you could not verify is written as `[unknown: <what is missing> → <how to obtain it>]` — never as fact.

## §4 Dossier structure

The document opens with the mandatory 5-line header (what this is · why it matters · what I need from you · read next · confidence), then:

| § | Section | Contract |
| --- | --- | --- |
| 1 | **What is being asked** | The ticket text (quoted, ≤10 lines) + your reading of it in 2 sentences. Flag any divergence between the two |
| 2 | **Expected outcome** | Observable result — literal values (HTTP code, UI text, row count, command output). "Works correctly" is not an outcome |
| 3 | **Where to work** | Candidate files grouped by module, each with path + why. Mark NEW vs CHANGE. State the estimated file count and the largest churn area |
| 4 | **Constraints** | Conventions, logged decisions, contracts that cannot move (API shape, schema, env vars), security/RLS/PII rules, platform limits. Cite the source of each |
| 5 | **Dependencies & prior art** | Existing code to reuse, related tickets/PRs, external services, migrations order, anything that must land first |
| 6 | **Risks** | Max 5. Trigger → consequence → handled or open. No severity theatre |
| 7 | **Open questions** | Max 5, ordered BLOCKER → MAJOR → MINOR, each in the `che-interrogate` §4 object shape (stable id, evidence, why_it_blocks, options, recommended, default_if_unanswered) |
| 8 | **Handoff to `/che-spec`** | Suggested `slug`, `change_class`, `risk_level`, `estimated_files_max`, `supabase_rls_touch`, `new_dependencies`, roadmap phase, and the ids from §7 the user must answer first |

**`--deep` adds exactly four things** (never a parallel procedure): a flow diagram of the intended change, a module-by-module walkthrough, the contracts touched table, and alternatives considered with the reason each was rejected.

## §5 Readiness verdict (advisory, never blocking)

| Verdict | Condition | What the user sees |
| --- | --- | --- |
| `READY` | No BLOCKER, no unanswered MAJOR | "Pode ir para `/che-spec`" |
| `READY_WITH_ASSUMPTIONS` | MAJOR items exist and each has a `default_if_unanswered` | The assumptions listed verbatim, ready to be recorded in the SPEC frontmatter |
| `BLOCKED` | At least one BLOCKER | The blocking question(s) + the two options: answer, or abort |

The authoritative gate stays `che-spec` §1.6 / `che-act` §0.6. Because ids are stable, an answered question is **not re-asked** — pass the dossier as input source E.

## §6 Save + delivery

```bash
# related_id = <TICKET-KEY> (Mode A) | brief-<slug> (Mode B/C) | <first-key>-plus-<n> (Mode D)
CONTEXT_PATH="$(che output_path "context" "che-context" "<related_id>" "workspace" "md")"
```

Writes to `$CHE_WORKSPACE_SHARED/context/<related_id>/` — **durable**, because it feeds a SPEC that may be written days later. The helper hard-stops (`exit 99`) if the path would land inside the worktree.

Return these three lines last, so a caller can parse them:

```text
CONTEXT_PATH=<absolute path>
READINESS=READY|READY_WITH_ASSUMPTIONS|BLOCKED
BLOCKERS=<comma-separated ids or NONE>
```

**Language.** Artifact in English. Chat delivery in the user's language, 4 sections and ≤400 words: 📍 what was investigated · 🧩 the ask and the expected outcome · ⚠️ the top 3 constraints/risks · ❓ the blocking questions or "none" + the `CONTEXT_PATH` and the single next command (`/che-spec`). Never dump the dossier into the chat.

## §7 Hard rules

1. **Never write a SPEC, never a plan, never a verdict.** The dossier informs; `/che-spec` decides the plan and `/che-review` judges code.
2. **Never invent.** No guessed ticket content, no imagined module, no assumed convention. Silence is written as silence.
3. **Read the repo, not just the ticket.** A dossier built from ticket text alone is a summary and must say so.
4. **Reuse before create.** If §3.4 finds an existing implementation, that is the headline of §4.5 and it must be stated in §1 of the chat.
5. **Every finding carries evidence.** No pointer → `[unknown: …]`.
6. **Storage boundary.** Nothing Che writes lands inside the user's repository.
7. **Secret scan (light).** A raw key, token or credential found anywhere while reading is flagged in §4.6 and routed to `che-compliance`.
8. **Do not duplicate.** Evidence hierarchy and question shape live in `che-interrogate`; ticket retrieval lives in `che-explain` §1.B. Reference them.
