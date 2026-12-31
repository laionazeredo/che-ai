# 🌍 Che — Global Slash Commands Reference

These are slash commands the user can type in the chat to interact with the che.
The agent MUST recognise these and react immediately.

> Convention: `/che-*` commands are global and work on ANY repo / worktree.
> All commands first validate: "is the worktree confirmed?" If not, block and ask for worktree path.

---

## 🏗 ARCHITECTURE: Commands vs Skills (CANONICAL — TOP LEVEL — DO NOT DUPLICATE)

> **Conceptual difference:** Commands = UX entry point (slash `/che-X`) ↔ Skills = content/executor of work.
> DO NOT turn ALL commands into skills. The separation below is intentional (KISS).

### Category A — 43 "heavy" commands = PREFLIGHT VALIDATION WRAPPER → invoke corresponding Skill / CLI module:
| Command | Skill / module | Why separate wrapper? |
|---|---|---|
| `/che-architect` | `che-architect` | Strategic system design: stack, infra, security, compliance, accessibility, and operations. |
| `/che-archeology` | `che-archeology` | Infers project Intent and Roadmap from git history and merged PRs. |
| `/che-xray [worktree]` | `che-xray` | Scans tech stack, structure, and patterns. |
| `/che-onboarding [worktree]` | `che-onboarding` | Interactive Product & Architecture context capture. |
| `/che-spec [input] [worktree] [slug]` | `che-spec` | §19 binding preflight (confirmed worktree + level 2 created) → skill generates/validates SPEC in $CHE_WORKSPACE_SHARED. 5 input sources. Approved gate. **DOES NOT depend on /che-act — runs alone.** |
| `/che-plan [worktree] [slug]` | `che-plan` | Preflight SPEC Approved → skill transforms spec into Jira/Linear/ClickUp tickets with BDD ACs. |
| `/che-act` | `che-act` | Worktree preflight → skill executes §0.5 SPEC GATE (auto-invokes che-spec if none Approved) → scope capture + TASK GRAPH. |
| `/che-parallel` | `che-act` → `che-executor-dispatcher` | Worktree preflight + force_parallel flag + error if not parallelisable. |
| `/che-ship` | `che-ship` | Worktree preflight + `gh auth` + no-secret-staged check → skill commits/push/PR. |
| `/che-yolo` | `che-yolo` | Two entries: an Approved SPEC, or a che-context dossier (YOLO generates + approves the SPEC, creates the worktree). → `che-act` (`REVIEW_MODE=FINAL`) → manual plan gate → `che-ship` (5 gates enforced) → `che-manual-test-executor` → PR evidence (images via `gh --attach`, text inline) → bounded review loop → `gh pr ready`. Stops on any gate block; never merges. |
| `/che-sprint-plan [source] [--start] [--end] [--name] [--parallelism] [--add\|--remove]` | `che-sprint-plan` | Project preflight → triage tickets (ready / needs-clarification / blocked) + dependency map → clarify everything unclear → day-by-day plan with parallel waves (≤ parallelism, default 3) → save `sprint-plan.md` under `~/.che-workspaces/<slug>/sprints/<start>_<end>__<name>/`. Supports `--add`/`--remove` mid-sprint. |
| `/che-sprint-review [sprint]` | `che-sprint-review` | Project preflight → gather per-task terminal status/dates (GitHub `gh api` · Linear/Airtable MCP · else ask) → verify delivery vs plan → write `sprint-review.md` with per-task report + project metrics (throughput, cycle time, plan accuracy, carry-over, blocker rate). |
| `/che-fix` | `che-debugger-bugfix` | Worktree preflight + capture 4 required inputs → skill runs scientific debug loop. |
| `/che-review` | `che-code-review` | Preflight `gh auth` + parseable PR URL → skill pulls diff + metadata + 4-category review. |
| `/che-simplify [target] [--goals=...]` | `che-simplify` | Plan reduction under fixed goals: classifies essential vs accidental complexity, proposes the smallest plan that still meets the goals, with a decision trail. Target = task-graph / gh-stack / spec / worktree. |
| `/che-refactor <worktree> --scope=...` | `che-refactor` | Behaviour-preserving refactoring (Fowler). Precondition: green test safety net (missing coverage → characterization tests first). Never runs inside /che-ship. |
| `/che-explain` | `che-explain` | Input preflight (gh auth for PR / MCP for ticket / worktree for branch) → DIDACTIC explanation with Mermaid diagrams + attention points. Default = simple and short; `--deep` = technical depth (3 diagrams, walkthrough, design decisions, contracts, edge cases, how to test). DIFFERENT from /che-review (blocking verdict) and /che-spec (formal plan). |
| `/che-context <ticket\|brief\|doc\|worktree>` | `che-context` | Ticket contextualisation dossier BEFORE `/che-spec`. Investigates ticket + comments (MCP), repo code, docs/ADRs, project context artefacts and past decisions → ONE durable dossier (ask, expected outcome, where to work + blast radius, constraints, dependencies/prior art, risks, open questions with severity, handoff block). Returns `CONTEXT_PATH` / `READINESS` / `BLOCKERS`; feeds `/che-spec` as input source E (no re-ask). Default concise, `--deep` adds diagrams + module walkthrough. NOT a gate, never writes a SPEC, never a verdict. |
| `/che-manual-test` | `che-manual-test-executor` | Worktree preflight + §19 session binding + resolves the plan + **`che manual-plan validate` gate** + capability probe (browser / terminal / video) → executes each AC's executable contract via **Chrome DevTools MCP** (UI) and the **terminal** (HTTP/API) + screenshot/video/console/network evidence + final report. DIFFERENT from /che-qa (QA = only automated build/lint/test commands). |
| `/che-manual-plan [--worktree ...] [--path ...]` | `che-manual-plan` | `che manual-plan sync` scaffolds the plan (or migrates a legacy prose one) → fills each AC's executable contract from the SPEC / ticket / diff → `che manual-plan validate` is the gate. Idempotent: updates if it exists, creates if it does not. Feeds /che-manual-test (executes) and /che-manual-verification (renders for a layperson). |
| `/che-manual-verification [target] [--worktree ...] [--lane auto\|local\|preview\|remote]` | `che-manual-verification` | Reads the session context (ticket + SPEC + diff + PR + existing manual_test_plan) → WRITES a plain-language guide a non-technical person can execute: what was implemented/changed/fixed, numbered steps for local or PR-preview verification, the route to a deployed environment when neither is possible, and the evidence to capture (logs, screenshots, video). DOES NOT execute the steps (that is /che-manual-test) and gives no verdict (that is /che-review). |
| `/che-pr-comments` | `che-pr-comments` | Preflight `gh auth` + PR URL → skill downloads comments + classification + triage. |
| `/che-ci-fix` | `che-ci-fixer` | Preflight `gh auth` + worktree → skill classifies R1-R9 + applies minimal fix. |
| `/che-design` / `/che-figma` | `che-social-ui-designer` | Asks mode (A Social Media / B UI-UX / C Design System) + file save path → skill uses open-pencil MCP to build everything locally. |
| `/che-export [--include-db] [--db-size-limit-mb=N]` | `che_core.portability` | Exports project durable data (L2+L3) to a portable archive. **NEW: optional `--include-db` flag includes SQLite state+rag databases if size <= limit (default 250MB). |
| `/che-import [--include-db]` | `che_core.portability` | Imports project durable data from an archive, resolving conflicts. **NEW: optional `--include-db` flag also restores SQLite databases (conflict = suffix `--import-<timestamp>`). |
| `/che-task [list|show|resume|set-status|graph-summary]` | `che_core.task_engine` | Multi-domain task graph picker + ACTIVE_TASK_ID bind in registry + recommends downstream command (che-act / che-design / che-spec) by task envelope domain. |
| `/che-config [--lang-chat=...] [--lang-docs=...] [--lang-report=...] [--pt-check=...]` | `che_core.cli config` | **NEW:** Set session configuration flags (chat language, docs language, PT detection). |
| `/che-worktree [add|list|show|remove]` | `che_core.worktrees` | **NEW:** Manages worktrees (`~/.che-workspaces/<project-slug>/worktrees/<name>/`). A worktree is the only level that binds a filesystem path, and it requires a git repo. |
| `/che-project [init|list|remove|restore|trash-list]` | `che_core.workspaces` | **NEW:** Manages flat projects (`~/.che-workspaces/<project-slug>/`). A project is identified by an explicit slug and binds no path. |
| `/che-eject [plan|trash-list|restore]` | `che_core.eject` | **NEW:** Ejects Che safely and reversibly. Detects install_kind (git-clone / copy-install), uninstalls adapters via official scripts, moves whitelist to `.trash/che-eject/` (never rm), cleans client `.gitignore` snippets + restore. 3 mandatory safety gates: `--dry-run default`, `--confirmed`, `--i-know-what-im-doing`. Absolute blacklist: `user_rules/`, `bindings/registry.jsonl`, `memory/`, `.git/`, `node_modules/`. |
| `/che-query --sql "..." [--bind ...] [--force]` | `che_core.state_store` | Parameterized SQL query in SQLite state store. Default READ ONLY (SELECT / EXPLAIN / PRAGMA). Needs explicit `--force` for writes. |
| `/che-sanitize [--max-age-days=N] [--max-decisions=N] [--dry-run]` | `che_core.state_store` | Sanitize state store: purge old decisions/bindings/sessions + VACUUM. **MANDATORY `--dry-run` default** before effective (flag only passes on 2nd command without dry-run. **Filesystem SSOT INTACT**: reversible purge via `rebuild-index`. |
| `/che-search "..." [--top-k=N] [--scope=all\|tasks\|specs\|decisions\|envelopes]` | `che_core.state_store` | Full-text search FTS5 + BM25 ranking. Pre-flight: rebuild if DB older than decisions.log mtime. |
| `/che-rag [build-index|search] [--provider=auto\|none\|openai\|st] [--top-k=N] [--no-hybrid]` | `che_core.rag` | Hybrid RAG BM25(40%) + vector(60%). Incremental build by chunk hash. OPTIONAL sqlite-vec. `none` zero-dep fallback ALWAYS works without pip install. |
| `/che-brain [show\|scaffold\|capture\|distill\|apply\|ask] [--project=<slug>] [--domain=<slug>] [--text=<s>\|--file=<path>\|--kind=<k>] [--note=<name>] [--ops=<json\|@file\|->] [--query=<s>]` | `che_core.brain` | **NEW:** Project brain — the shared context every session reads. Three parts: `glossary.md` (vocabulary) + `<domain>/conventions.md` (observed practice per domain) + `notes/*.md` (raw capture, one file per note). Two speeds: `capture` drops raw material, `distill` proposes it into glossary/conventions via a dry-run diff (`--no-dry-run --confirm` writes). Feeds the planning (che-architect, che-archeology, che-spec) and execution (che-act) phases. |
| `/che-figma [mode]` | `che-social-ui-designer` | Alias of `/che-design` — same 4-mode pipeline (Social, UI-UX, Design System, Logo & Branding) with an explicit Figma-backend preference. |
| `/che-graph [worktree]` | `che-graph` | Local AST knowledge graph over the repo (`refresh` / `query` / `path` / `stats`). No network. |
| `/che-merge [worktree]` | `che-merge-resolver` | Per-hunk merge-conflict resolution with minimum blast radius; ambiguous hunks always ask. |
| `/che-scope-check <target>` | `che-scope-checker` | Scope + LEAN audit of a PR or local worktree against the spec / task graph. |
| `/che-ui-testing [scope]` | `ui-testing-contracts` (helper skill — **not yet shipped**) | RTL priority order, Playwright `byTestId` boilerplate and the `data-testid` convention lint. |
| `/che-iterate <prompt>` | `che-iterate` | Applies a follow-up prompt (a change OR an analysis) to the CURRENT bound worktree or an open PR under the SAME slice standards: a mini-envelope (CAN TOUCH / CAN CREATE / CANNOT TOUCH) bounds the blast radius and `che-developer` runs its TDD loop + 5-axis improvement round; an analysis-only prompt writes nothing and leaves `git status` clean. Never merges. |
| `/che-last-pass <PR_URL> <worktree>` | `che-last-pass` | Bounded pre-review quality pass over an open PR: `che-code-review` fixes every CRITICAL/HIGH then pushes, checks security + performance, confirms the increment updated the documentation and considered observability (reusing `che-scope-checker` CHECK 3/4), and refreshes the PR body. Never merges, never force-pushes. |

### Category B — 5 "light" commands = lightweight inline (5 lines to read/write markdown) → **DO NOT become skills (KISS)**:
| Command | Inline implementation | Why NOT a skill? |
|---|---|---|
| `/che-status` | Read `task_graph.md` → count buckets → print status (Portuguese) | Skill would be 10 lines, overhead > value. |
| `/che-skip` | Append `decisions.log.jsonl` (SKIP GATE entry) + mark `task_graph.md` gate as skipped | 3 lines of file writing. |
| `/che-decisions` | Read `decisions.log.jsonl` → summarise (Portuguese) | 2 lines read + summarise. |
| `/che-summary` | Use SM logic to generate interim summary structure | 8 lines summary object assembly. |
| `/che-abort` | Write ABORTED in `session.md` + `task_graph.md` | 2 writes + confirm. |

### Category C — internal skills invoked by the flow (NO slash command):
| Internal skill | Invoked by | Purpose |
|---|---|---|
| `che-interrogate` | `che-spec` §1.6 (mode `intake`, on the RAW ticket/brief) · `che-act` §0.6 (mode `act`, before scope capture) | Readiness gate: sufficiency, internal coherence (incl. contradictions across multiple tickets), consistency with implemented code / past decisions / conventions, market practice last. Max 5 questions per round, 2 rounds; blocks on BLOCKER + MAJOR only. |

### Strict rule (KISS):
- If a "light" command DOES NOT exceed ~15 lines of logic → inline.
- If it grows beyond → extract to skill.
- DO NOT create a 5-line skill.

---

## `/che-xray [worktree]`
**What it does:** Scans the repository to identify tech stack, monorepo structure, folder conventions, code patterns, tests, CI, DB, and services. Generates a 12-section `project_profile.md` persisted in the global project registry (Level 1.5).
**When to invoke:** First time Che touches a repo, or to refresh context after significant architectural changes.
**Agent action:** Call `che-xray` skill.

---

## `/che-onboarding [mode:--show|--bootstrap] [worktree]`
**What it does:** Captures durable **human** context: Product Pitch, Personas, Roadmap, Business Logic, and Manual Architecture. Complements `/che-xray`. Stored in `.registry/projects/<slug>/`.
**When to invoke:** After `/che-xray` and before `/che-spec` for new projects.
**Agent action:** Call `che-onboarding` skill.

---

## `/che-architect`
**What it does:** A strategic architecture partner that helps design a complete system from a business idea. Iteratively covers stack, infra, security, compliance, accessibility, localisation, observability, and operations.
**When to invoke:** Before starting a new repository or when refactoring/designing a major new system component.
**Agent action:** Call `che-architect` skill.

---

## `/che-archeology`
**What it does:** Infers the project's strategic backbone (Intent and Roadmap) by analysing git history, merged PRs, and README evolution.
**When to invoke:** When adopting an existing project into the Che framework to establish Specflow alignment.
**Agent action:** Call `che-archeology` skill.

---

## `/che-spec [input_type:ticket|prd|desc|existing|context] [input_value] [worktree] [slug]`

**What it does:** Standalone entry-point for generating or validating a **Che Execution Specification (SPEC)** — anti-hallucination/anti-scope-drift planning artifact that replaces legacy PRDs. Saves DURABLE in `$CHE_WORKSPACE_SHARED/specs/<slug>/<ts>-spec.md` (outside sessions/, outside user worktree). 5 accepted input sources: (A) existing Approved SPEC; (B) Ticket URL (Linear FLO-XXX / ClickUp / GitHub Issue); (C) legacy-project PRD path (.md); (D) brief inline description with iterative prompts; (E) a `che-context` dossier — reuses its file inventory, constraints and risks and does NOT re-ask the questions it already answered.
**When to invoke:** User wants to draft/update a SPEC **before** /che-act, or standalone for planning document, or when SM §0.5 auto-invokes it because no Approved SPEC exists.
**Agent action on this command:**
1. IMMEDIATELY call `che-spec` skill.
2. Preflight: check existing Level 1 binding; if none, ask worktree + create 2-LEVEL binding first.
3. Skill executes 4-source flow → validates §4 7 checks → 1-pass approval loop → atomic temp+mv save.
4. **Returns last 2 parseable lines for SM:**
   ```
   SPEC_PATH=<absolute without quotes>
   SPEC_STATUS=Approved|Draft
   ```
5. Append `[SPEC] <slug> <status> saved at <ISO>` in `$CHE_WORKSPACE_SHARED/decisions.log.jsonl`.
**Syntax examples:**
```
/che-spec input=ticket https://linear.app/acme/issue/FLO-745 slug=api-fail-closed
/che-spec input=prd docs/prd/payments/refunds.md slug=refund-flow
/che-spec input=desc slug=fix-qr-scan "QR scanner does not validate already used ticket"
/che-spec input=existing slug=api-fail-closed
```

---

## `/che-plan [worktree] [slug]`
**What it does:** Transforms an Approved SPEC into structured tickets in project management tools (Linear, ClickUp, Jira). Decomposes complex specs into Epics with sub-tasks, goals, and dependency graphs.
**When to invoke:** After `/che-spec` is Approved and before `/che-act` starts, to sync technical plans with the team's project management tool.
**Agent action:** Call `che-plan` skill.

---

## `/che-act [input_type:ticket|prd|desc] [input_value] [--slug=slug]`

**What it does:** Triggers the full che flow from Phase 0. **SM §0.5 auto-invokes `/che-spec` automatically if no Approved SPEC exists in worktree**, accepting same input args (ticket/prd/desc) and passing them to che-spec.
**When to invoke:** User wants to start implementing a feature/bugfix through the simulated Agile team.
**Agent action on this command:**
1. IMMEDIATELY call `che-act` skill.
2. Scrum Master executes Pre-Flight (worktree path + `che compute_paths` → ensure_dirs + Level 2 binding).
3. **SM §0.5 SPEC GATE (before scope capture):** Glob `$CHE_WORKSPACE_SHARED/specs/**/*.md` (canonical; if empty, fall back to the legacy `$CHE_WORKSPACE_SHARED/spec_*.md`) → parse Approved. If 0 OR user provided input → **automatically invoke che-spec Skill**, passing user input args (ticket/prd/desc).
4. Capture 2 return lines: `SPEC_PATH` + `SPEC_STATUS`. Gate: Approved → releases Scope Capture; Draft → offers (A) `[SPEC-OVERRIDE]` Override logged in decisions / (B) Stop, finish SPEC later via standalone `/che-spec`.
5. Scrum Master proceeds to Scope Capture.
**Syntax examples:**
```
/che-act "Implement Stripe Connect onboarding flow"
/che-act --slug=feat-stripe-connect input=ticket https://linear.app/acme/issue/FLO-123
/che-act input=prd docs/prd/stripe-connect.md --slug=feat-stripe-connect
```

---

## `/che-status`

**What it does:** Prints a concise status report of the CURRENT che session.
**When to invoke:** User wants to see where we are in the TASK GRAPH progress.
**Agent action:**
1. Run `eval "$(che compute_paths WORKTREE_ROOT SESSION_ID)"` → look for `task_graph.md` at `$CHE_WORKSPACE_SHARED/task_graph.md` (OUTSIDE worktree).
2. If not found → "No active che session in this worktree. Use `/che-act`."
3. If found → print in Portuguese:
   - Which task is IN_PROGRESS and in which phase (scope/qa/compliance)
   - Counts: Total / TODO / SCOPE_OK / QA_OK / DONE / BLOCKED
   - List of blocked tasks, if any
   - Warnings: tasks near bursting 2 iterations
   - Artifact paths (all OUTSIDE worktree): `$CHE_WORKSPACE_SHARED/` (durable) + `$CHE_SESSION_DIR/` (ephemeral)

---

## `/che-skip <gate> <task-id or "ALL"> <reason>`

**What it does:** Override gate (use with EXTREME CAUTION). Logs the skip with reason and user consent.
**When to invoke:** User explicitly wants to skip a quality/compliance gate (e.g., urgency patch, SM decides scope validation already done manually).
**Valid `<gate>` values (exact):**
- `scope` — skip SM scope validation for a task
- `qa` — skip QA (build/lint/typecheck/tests) stage
- `compliance-light` — skip per-task compliance stage
- `compliance-heavy` — skip FINAL heavy compliance stage (EXTREMELY RISKY — disallow unless user insists TWICE)
**Agent action:**
1. Confirm user wants to skip this gate (ASK if reason was not provided).
2. For `compliance-heavy`: require EXPLICIT confirmation TWICE. Print a huge warning in Portuguese: "This will release without deep security check. Continue anyway?"
3. Append to `decisions.log.jsonl`:
   - `[<date>] [SKIP GATE] <gate> — reason: <reason> — user-approved`
4. Proceed flow as if the gate passed (mark in TASK GRAPH: `QA_OK (SKIPPED — see decision.log)`.

Syntax examples:
```
/che-skip qa T3 reason:"hotfix for staging - unit tests broken by unrelated infra"
/che-skip compliance-light ALL reason:"manually reviewing a huge PR; will redo compliance at the end"
```

---

## `/che-decisions`

**What it does:** Reads and prints (summarised) all entries from `decisions.log.jsonl` for the current session.
**When to invoke:** User wants to review trade-offs made so far.

---

## `/che-summary`

**What it does:** Generates an immediate interim summary (even if not all tasks are done) using the final_summary structure.
**When to invoke:** User wants a status dump before the che finishes naturally.

---

## `/che-abort`

**What it does:** Marks session as ABORTED. Writes a final aborted status to session.md and task_graph.md. Does NOT delete any files. Changes to code so far remain in worktree.
**When to invoke:** User wants to abandon this session before completion.
Agent action: ask confirmation first.

---

## `/che-parallel <optional worktree> [--max-parallel=3] [--serial]`

**What it does:** Explicit trigger for the parallel execution mode of the che. Different from `/che-act`: `/che-act` auto-picks serial vs parallel based on preconditions and asks you to confirm; `/che-parallel` explicitly ENABLES parallel mode and errors out early (instead of falling back) if parallel preconditions can't be satisfied.
**When to invoke:** You KNOW your tasks in task_graph.md are parallel-safe (independent files) and you want to force fan-out of 2-4 Devs at once instead of sequential. Or if auto-detection in /che-act passed but you want to override `max_parallel` cap.
**Agent action:**
1. Invoke `che-act` with flag `force_parallel=true`.
2. If any task envelope's `Blast Radius` still has globs → ERROR + demand user enumerates files (NO serial fallback). Parallel-or-bust when command is explicitly `/che-parallel`.
3. Otherwise: user confirm → call `che-executor-dispatcher`.
4. Same outputs as che-act (execution_batches.md, merge_audit, batch_execution_report, manual_test_plan, final_summary).
**Flags:**
- `--serial`: Forces sequential, one task at a time. Use when parallel causes issues and you want debug single-task mode.
- `--max-parallel=N`: Overrides concurrency cap. Max allowed value 4; if user passes >4, clamp to 4 + warning.
- `--purge-stale-locks`: Auto-purges `$CHE_SESSION_DIR/_locks/*.lock.json` from aborted runs — resolve path via `che compute_paths` (asks confirm unless this flag present; NEVER inside worktree).
**Syntax examples:**
```
/che-parallel --max-parallel=4
/che-parallel /abs/path/to/worktree
/che-parallel --serial     # force sequential for debugging
```

---

## `/che-ship`

**What it does:** End-of-development ship: atomic conventional commits, push (creates remote branch if missing), opens a DRAFT PR against the default branch with a **readable PR body for low-context reviewers** (5 canonical sections, acronyms expanded first use, every change includes user impact, risks explain consequences, default English), assigns the PR to you (the user).
**When to invoke:** You finish a feature/bugfix, you're confident the worktree is correct, and you want commit + push + open PR. Can run AFTER the che loop ends, or standalone for any worktree.
**Agent action:**
1. Invoke `che-ship` skill.
2. Preflight: worktree confirmed; `gh auth status` OK; no secret files staged.
3. Propose a numbered atomic commit plan grouping the diff into conventional commits.
4. Wait for your explicit APPROVAL of the commit plan.
5. Apply each commit individually.
6. `git push --no-verify --set-upstream origin <branch>` (creates remote if missing).
7. Build readable PR body (default English; Portuguese only if YOU explicitly request) from: `$CHE_WORKSPACE_SHARED/manual_test_plan.md` + `PR_DESCRIPTION_TEMPLATE.md` (filled style reference, follow it strictly) + relevant decisions from `$CHE_DECISIONS_PATH`. Resolve paths via `che compute_paths`; NEVER read from inside the Che checkout folder (e.g. `<WORKTREE_ROOT>/.che-ai/*` or legacy `<WORKTREE_ROOT>/.trae/*`). Anti-pattern: never nest the Che source checkout inside a user project repo. Enforce §A-4.2 process gates (acronyms expanded, 1 bullet = 1 change + why, risk→consequence, plain steps to verify, ≤50 lines total).
8. Open DRAFT PR against default branch → assign to `@me` → print PR URL.
**Syntax examples:**
```
/che-ship
/che-ship --ticket PROJ-123 --slug feat-stripe-connect
/che-ship --draft-pr-title "feat(payments): Stripe Connect onboarding"
```

---

## `/che-yolo <project> [worktree] [spec] [--context=<dossier>] [--qa=minimal|normal|full] [--max-slices=N]`

**What it does:** End-to-end autonomous delivery with **two entry points**. **Mode A** from an **Approved SPEC**: implements every vertical slice (`che-act` with `REVIEW_MODE=FINAL`, one commit per slice), validates the manual test plan, ships a DRAFT PR through the 5 executable gates, executes the plan, attaches the evidence on the PR with `gh pr comment --attach`, runs a bounded post-PR code-review loop (≤5 iterations) and marks the PR ready when CI is green. **Mode B** from a **che-context dossier**: generates the SPEC accepting all defaults, creates the worktree and approves the SPEC, then continues exactly as Mode A.
**When to invoke:** You accept reviewing only at the end — either the SPEC is already Approved, or you hand a dossier and let YOLO generate and approve the SPEC. This is the one command that removes the per-slice, per-commit and per-setup approvals.
**Agent action:**
1. Resolve the entry mode (`--context=<dossier>` → Mode B; otherwise Mode A).
2. Invoke `che-yolo` skill.
3. Preflight: Mode A → worktree + project confirmed, Approved SPEC (never auto-approved in Mode A); Mode B → project confirmed, worktree created by the skill; `gh auth status` OK **and** `gh pr comment --help` lists `--attach` (gh ≥ 2.99.0 — else STOP and ask to upgrade); not on the default branch.
4. State what runs unattended and which gates still block.
5. Run: (Mode B: generate + approve SPEC → create worktree) → act → manual plan gate → ship (also posts the publishable-SPEC comment) → execute plan → PR evidence (images via `gh --attach`, text inline) → review loop (≤5) → `gh pr checks` green → `gh pr ready` → report.
**Hard stops:** SPEC not Approved (Mode A) · structural task-graph violation · red slice twice · invalid plan after one repair · any ship gate 🔴 · setup failure · any AC `FAIL`/`BLOCKED` · review loop exhausted · CI red. On a stop, it reports and calls you.
**Never:** merge, force-push, rewrite slice commits, skip a gate, commit evidence into the repo, create a release for evidence, write a local machine path into anything posted to GitHub, or mark a PR ready on unverified behaviour.
**Windows:** only `che`, `gh` and `git` are used — no bash-only utilities, no `eval`; paths come from `che output_path`.
**Syntax examples:**
```
/che-yolo acme /abs/path/to/worktree
/che-yolo acme /abs/path/to/worktree --qa=normal --max-slices=6
/che-yolo acme /abs/path/to/worktree /abs/specs/20261120-spec.md
/che-yolo acme --context=/abs/context/20261227-dossier.md
```

---

## `/che-fix <optional worktree>`

**What it does:** Bug fix che (DIFFERENT from feature che). Scientific debug loop: user provides expected behaviour + reproduction steps. Debugger expert builds hypotheses, instruments, reproduces, analyses, applies minimal fix + regression test, demonstrates it to you with clear steps to verify or shows the failing→passing test run.
**When to invoke:** You want to report an existing bug / wrong runtime behaviour and have it fixed. NOT for feature work.
**Agent action:**
1. Invoke `che-debugger-bugfix` skill.
2. Preflight: worktree path confirmed (ASK if missing).
3. Capture REQUIRED inputs from you: (a) expected behaviour, (b) actual bug behaviour, (c) exact numbered reproduction steps, (d) ticket reference if any.
4. Baseline: REPRODUCE the bug fresh → capture evidence (logs, stacks, HTTP).
5. Debug loop (max 5 iterations per bug): HYPOTHESIZE → INSTRUMENT → REPRODUCE → CONFIRM/REFUTE root cause.
6. Once root cause confirmed: write failing test → apply minimal fix → confirm test passes.
7. Deliver to you: (i) demo how to manually verify by running reproduction steps (before bad → after good), (ii) which files changed, (iii) where regression test file lives.
8. If stuck 5 iterations: stop, report what hypotheses were REFUTED, ask next steps.
**Syntax examples:**
```
/che-fix "HTTP 500 when submit order without customer_id"
/che-fix expected:"Dashboard shows £0.00 always even with sales" actual:"shows 0" repro:"1. login ...
```

---

## `/che-review <PR_URL> --ticket <LINEAR_OR_JIRA_URL or --scope "text description">`

**What it does:** High-impact focused code review of a GitHub PR. Only flags BLOCKING issues — never bikeshed style/formatting. Focus areas: (1) runtime breakage / silent incorrect behaviour, (2) security / PII / compliance, (3) unjustified new dependencies / huge PR scope, (4) scope deviation from ticket/description.
**When to invoke:** You paste a link of a PR you want a fast, meaningful review for.
**Agent action:**
1. Invoke `che-code-review` skill.
2. Preflight: `gh auth status` OK. Confirm PR URL is reachable and parseable.
3. Pull PR metadata + diff + files list via `gh pr view --json`.
4. Pull ticket context / scope description from your args.
5. Run the 4-category review framework (Runtime / Security / Deps-blast-radius / Scope deviation).
6. Structured review report saved to disk: resolve canonical OUTSIDE-WORKTREE path via `che output_path "review" "che-code-review" "pr-<N>" "session" "md"` (NOT inside the Che checkout; NEVER hardcode `.trae/` or `.che-ai/` relative to worktree).
7. Verdict delivered to chat (Portuguese): 🔴 REQUEST CHANGES / 🟡 APPROVE WITH COMMENTS / 🟢 APPROVE, with numbered blocking issues.
8. **Comment matrix (LAST section of the report, §4-O):** ask `COMMENT_LANG` first, then one row per finding — ID, severity, blocking yes/no, `path`, `line`, `side`, and the literal comment — plus the exact `gh api repos/<OWNER>/<REPO>/pulls/<N>/comments` command pinned to that line (`-F line=N -f side='RIGHT' -f commit_id=…`). Comments are friendly, max 3 sentences, in `COMMENT_LANG`, always proposing a concrete fix: MEDIUM/LOW are explicitly non-blocking ("just a suggestion, feel free to ignore"), CRITICAL/HIGH say they block approval and why. The commands are emitted for YOU to paste; the skill never posts them on its own.
9. If user says "suba essa review oficial": use `gh pr review` with the report as body + request-changes / comment / approve flag.
**Syntax examples:**
```
/che-review https://github.com/myorg/myrepo/pull/42 --ticket https://linear.app/team/issue/PROJ-123
/che-review https://github.com/myorg/myrepo/pull/42 --scope "fix checkout 500 when empty cart"
```

---

## `/che-explain <PR_URL | TICKET_URL_OR_KEY | branch> [--deep] [--base origin/dev] [--worktree /abs/path]`

**What it does:** Didactic explainer. Answers "what is this about?" in plain language, with Mermaid diagrams and the attention points that matter. **DIFFERENT from `/che-review`** (verdict + blocking issues) and from `/che-spec` (formal plan with acceptance criteria). Three input modes: (A) **PR URL** — explains what WAS implemented; (B) **ticket** (Linear/ClickUp/GitHub issue URL or key) — explains what IS TO BE implemented, marking the diagrams as proposed design; (C) **branch or worktree** — explains what was implemented versus the base branch, split into already-committed / to-commit / untracked. Two depths: **default** = 5 short didactic sections + 1 flow diagram, written for someone who has never seen the code; **`--deep`** = 10 technical sections + architecture, sequence and flow diagrams, module-by-module walkthrough, design decisions and discarded alternatives, contracts touched, edge cases, how to verify.

**When to invoke:** You pasted a PR link, a ticket, or pointed to a branch/worktree and want to actually *understand* it — onboarding, handover, or a quick catch-up before a call. For blocking issues → `/che-review`. For a plan to build → `/che-spec`.

**Agent action:**
1. Invoke `che-explain` skill.
2. Preflight §1.0 (che CLI present + storage boundary) before any write.
3. Classify the input, first match wins: GitHub PR URL → Mode A; ticket URL/key → Mode B; `--worktree` / absolute path / branch name → Mode C.
4. Mode A: `gh auth status` OK, URL reachable → `gh pr view --json`, `gh pr diff --name-only`, `gh pr checks`, then read the diff body itself.
5. Mode B: retrieve the ticket via the matching MCP tool (`mcp_flockr-linear` / `mcp_laion-clickup` / `mcp_github`); if it returns nothing usable → ASK for the description, never guess. Read the code the ticket will touch.
6. Mode C: worktree confirmed, §19 session binding read (ask on mismatch). Resolve the base branch by auto-detect, and if ≥2 candidates are equally valid → AskUserQuestion instead of choosing silently.
7. Render at the requested depth (default 5 sections / 1 diagram, `--deep` 10 sections / 3 diagrams) using the §3 Mermaid rules — never draw a node not seen in the code or diff, and label new elements as new.
8. Save via canonical helper: `che output_path "explain" "che-explain" "<related_id>" "session" "md"` → resolves OUTSIDE the worktree to `$CHE_SESSION_DIR/explanations/<related_id>/`; NEVER hardcode `.trae/` or `.che-ai/` relative to worktree.
9. Deliver condensed 4-section summary in chat (§18 contracts, 250–500w) in the chat language, re-emitting the diagram with translated labels. Artifact stays English.

**Syntax examples:**

```
/che-explain https://github.com/myorg/myrepo/pull/42
/che-explain https://linear.app/acme/issue/FLO-745
/che-explain FLO-745 --deep
/che-explain --worktree /abs/path/to/worktree
/che-explain --worktree /abs/path --base origin/dev --deep
```

---

## `/che-context <TICKET_URL_OR_KEY | "brief text" | /abs/doc.md> [--worktree /abs/path] [--deep]`

**What it does:** Builds the **contextualisation dossier** you read BEFORE writing a SPEC. It reads the ticket and its comments, the code the ticket will touch, the repo docs/ADRs, the project context artefacts (`project_profile.md`, `architecture.md`, `product_context.md`, `roadmap.md`, glossary/conventions) and past decisions — then answers, in one durable document: what is being asked · what the observable outcome is · where to work (candidate files + blast radius) · what constrains the solution · what it depends on and what already exists to reuse · the risks · the open questions with severity · and a ready-to-paste handoff block for `/che-spec`.
**DIFFERENT from `/che-explain`** (comprehension, ephemeral session, no constraints/blast radius), from `/che-interrogate` (blocking gate that runs inside spec/act and returns questions only) and from `/che-spec` (which writes the SPEC).
**When to invoke:** A ticket or brief lands and you want to understand the terrain before committing to a spec — especially when the ticket is thin, when you suspect the feature partly exists, or when you need to know the restrictions before estimating.

**Agent action:**
1. Invoke `che-context` skill IMMEDIATELY.
2. Preflight §1: `che` CLI guard + `compute_paths` + `ensure_dirs`. No bound worktree → ASK for the absolute path and bind (§19); a dossier without a repo is fiction.
3. Classify the input, first match wins: ticket URL/key (MCP) → Mode A; free-text brief → Mode B; PRD/doc path → Mode C; several tickets → Mode D (cross-ticket contradictions become ONE finding).
4. Run the §3 pipeline in order: ticket + comments → project context artefacts → repo docs/ADRs → code reality (`che-graph query` when indexed, else Grep/Glob) → past decisions → blast-radius estimate. Every claim labelled `[verified: pointer]` / `[inference]` / `[unknown: … → how to obtain]`.
5. Write the 8-section dossier (5-line header first). Default = concise; `--deep` adds exactly four things: flow diagram, module walkthrough, contracts touched, alternatives considered.
6. Compute the advisory verdict `READY` / `READY_WITH_ASSUMPTIONS` / `BLOCKED` from §7 severities. It never blocks — the authoritative gate remains `che-spec` §1.6.
7. Save via `che output_path "context" "che-context" "<related_id>" "workspace" "md"` → `$CHE_WORKSPACE_SHARED/context/<related_id>/` (DURABLE; never inside the worktree).
8. Return the last 3 parseable lines: `CONTEXT_PATH=<abs>` · `READINESS=<verdict>` · `BLOCKERS=<ids|NONE>`.
9. Deliver a ≤400-word chat summary in the chat language (4 sections: what was investigated · the ask + expected outcome · top 3 constraints/risks · blocking questions or none) + the path + ONE next command.

**Hard rules:** never writes a SPEC or a plan · never a verdict · never invents ticket content or a module · reuses before proposing to create · flags any secret found while reading and routes it to `che-compliance` · passes the dossier to `/che-spec` as input source E so answered questions are not re-asked.

**Syntax examples:**

```
/che-context https://linear.app/acme/issue/FLO-745
/che-context FLO-745 --deep
/che-context "Refund flow must fail closed when the PSP times out"
/che-context /abs/docs/prd/refunds.md --worktree /abs/path/to/worktree
/che-context FLO-745 FLO-752        # several tickets — contradictions consolidated into one finding
```

---

## `/che-manual-test <--worktree /abs/path> [--task-id <slug> OR --plan-path <abs/path/to/manual_test_plan.md>]`

**What it does:** Executes a **validated** manual test plan step-by-step. UI steps run on the **Chrome DevTools MCP** (navigate, snapshot, click, fill, press, wait) and HTTP/API steps run in the **terminal** — so the API lane works with or without a browser. Records evidence per acceptance criterion (screenshots, optional `.mp4` video via `screencast_start`/`screencast_stop`, console log, network log, API responses) and delivers a report with a verdict per AC. DIFFERENT from `/che-qa` (automated build/lint/test only). Safety: never touches production without two confirmations, mandatory setup approval gate, and a **capability probe** so a missing tool degrades the run instead of crashing it.

**When to invoke:** `/che-manual-plan` has produced a plan whose `che manual-plan validate` exits 0, and you want the AGENT to execute it instead of a human. If the plan is still prose, run `/che-manual-plan` first — this command refuses to guess.

**Agent action:**
1. Invoke `che-manual-test-executor` skill IMMEDIATELY.
2. Preflight #1: confirm worktree path + validate §19 session binding (mismatch = block question).
3. Preflight #2: resolve the plan → `--plan-path` given → use it; else `che manual-plan sync "$WORKTREE_ROOT"` prints the newest plan; nothing printed → AskUserQuestion.
4. **Preflight #3 — the gate:** `che manual-plan validate "$PLAN_PATH"` must exit 0. On failure, stop and offer `/che-manual-plan`.
5. **Preflight #4 — capability probe** (before any setup command): browser (`list_pages`), terminal HTTP, video. Record `CAPABILITIES` in the report; a missing capability marks the affected ACs `BLOCKED`, never `PASS`.
6. **MANDATORY setup approval GATE:** ask user (A=Execute setup, B=Skip app already running, C=Cancel).
7. **AC Execution Loop:** each contract step in order → `goto`/`click`/`fill`/`press`/`wait`/`assert` via CDP, `api` via the terminal, `manual` as `HUMAN_REQUIRED`. A locator is resolved from a **fresh** `take_snapshot` (never a cached `uid`, never a CSS path). Verdict ✅/⚠️/❌/⏭️ per AC; one page per AC (`new_page` / `close_page`).
8. **Smoke S1..S4:** build · login · three top-level pages · console errors + server log tail.
9. Build the report per `references/MANUAL_TEST_EXECUTION_REPORT.md` → save via `che output_path "qa" "manual-test-execution-report" "<task-id>" "session" "md"` (OUTSIDE the worktree).
10. Deliver condensed summary in chat (§18 contracts, ≤400w, 4 sections: status + AC counts + failing steps ≤3 bullets + report/evidence/plan links + 1 deep-dive offer).

**Syntax examples:**
```
/che-manual-test --worktree /abs/path/to/worktree --task-id feat-PROJ-123-Process-a-refund
/che-manual-test --worktree /abs/path --plan-path /abs/che-ws-shared/some-other/manual_test_plan.md
```

---

## `/che-manual-plan [--worktree /abs/path] [--path <plan.md>] [--slug <feature-slug>]`

**What it does:** Creates or updates the manual test plan in the **executable-contract format**. `che manual-plan sync` scaffolds a new plan or inserts the missing contract skeletons into an existing one (idempotent, never rewrites prose); the skill fills each acceptance criterion's block from the SPEC / ticket / diff; `che manual-plan validate` is the gate. A legacy prose plan is migrated in place by the same command.
**When to invoke:** After `/che-act` (which already produces the plan) when you need to add or fix contracts; before `/che-manual-test` (which refuses a plan that fails the gate); or when you want the plan to become the single source for the human guide, the executor and the PR body.

**Agent action:**
1. Invoke `che-manual-plan` skill IMMEDIATELY.
2. Preflight: worktree confirmed; source of truth = existing plan · Approved SPEC · ticket · diff (never invent an AC).
3. `che manual-plan sync "$WORKTREE_ROOT" --slug "<slug>"` → take the printed path as `PLAN_PATH`.
4. Fill every `TODO`: `driver` · `lane` · `base_url` · `evidence` · `severity` · steps. Locators are accessibility-first (`role`+`name`, `label`, `text`); CSS/XPath are rejected. Assertions are literal text.
5. `che manual-plan validate "$PLAN_PATH"` must exit 0 (max two fix rounds; never weaken a check to silence it).
6. Report: status · coverage per driver · what a human must still do · next command.

**Syntax examples:**
```
/che-manual-plan --worktree /abs/path/to/worktree
/che-manual-plan --worktree /abs/path --path /abs/ws/manual_test_plan.md
/che-manual-plan --worktree /abs/path --slug feat-refunds
```

---

## `/che-manual-verification [target] [--worktree /abs/path] [--base origin/main] [--lane auto|local|preview|remote]`

**What it does:** Turns the session context into a **manual verification guide written for a non-technical person**. It answers three questions and nothing else: (1) what was implemented, changed or fixed in this increment — in plain language; (2) a numbered step-by-step to prove it by hand — environment setup, servers, requests, the exact expected result at each step, and the evidence to capture (logs, screenshots, short video); (3) when local or PR-preview testing is impossible, the exact route to a deployed environment (who deploys, how to know it is live, the access request, safe test data, the stop rule and the rollback) and how to verify there.
**DIFFERENT from `/che-manual-test`** (which EXECUTES an existing `manual_test_plan.md` in a real browser) and from `/che-review` (which issues a blocking verdict). This command only WRITES the guide.
**When to invoke:** Before asking a PM, support agent, client or new joiner to verify an increment by hand; or when you need the "how do we test this after deploy" path written down.

**Agent action:**
1. Invoke `che-manual-verification` skill IMMEDIATELY.
2. Preflight §0: `che` CLI guard + `compute_paths` + `ensure_dirs` + `assert_outside_worktree` (nothing lands inside the worktree).
3. Collect sources in fixed order: worktree diff vs base · PR (`gh pr view` / `gh pr diff --name-only` / `gh pr checks`) · ticket (MCP) · latest SPEC · `manual_test_plan.md` (reuse its AC wording and setup commands) · existing QA evidence · repository scripts.
4. Choose the cheapest lane that can observe the expected result: **A local** · **B PR preview** (preview URL from `gh pr checks` or PR comments) · **C after deploy**. Honour `--lane` when given.
5. Write the nine-section guide: what changed · prerequisites · lane · lane A steps · lane B preview · lane C deployed path · evidence checklist · failure-report template · not-verifiable-by-hand.
6. Save via `che output_path "verification" "che-manual-verification" "<related_id>" "workspace" "md"` → `$CHE_WORKSPACE_SHARED/verification/<related_id>/` (durable, OUTSIDE the worktree).
7. Deliver a condensed four-section summary in chat (§18, ≤400 words): status + chosen lane · what changed in ≤3 bullets · first three steps · refs + one offer.
**Hard rules:** never invent a command, URL, port, env-var name or role (`unknown — ask <role>` instead); never include a secret (names only); never execute the steps; never emit a merge verdict.

**Syntax examples:**
```
/che-manual-verification --worktree /abs/path/to/worktree
/che-manual-verification https://github.com/myorg/myrepo/pull/42 --lane preview
/che-manual-verification FLO-745 --worktree /abs/path --lane remote
```

---

## `/che-pr-comments <PR_URL>`

**What it does:** Scans every comment on a PR, classifies each one (human vs bot; valid actionable vs question vs nit vs outdated vs praise vs discussion). Produces a triage report with 3 outputs: (1) numbered implementation plan for comments we should act on, (2) pre-written ENGLISH polite responses for comments we decline/question, (3) comments we resolve silently. User approves the report → we implement + optionally post replies via gh.
**When to invoke:** PR has many review comments pending and you want a structured plan of what to fix vs how to reply.
**Agent action:**
1. Invoke `che-pr-comments` skill.
2. Pull ALL comments via `gh pr view --json comments,reviews` → flatten.
3. Classification framework: BOT vs HUMAN, then HUMAN → (CORRECTNESS, SECURITY, ARCHITECTURE, SCOPE CREEP, QUESTION, NIT, PRAISE, DISCUSSION, OUTDATED, DUPLICATE).
4. Triage report saved to `$CHE_WORKSPACE_SHARED/pr_comments/pr-<N>_<YYYYMMDD>.md` (resolve via `che compute_paths`; NEVER inside the Che checkout folder nested in a user project, e.g. `<WORKTREE_ROOT>/.che-ai/` or legacy `<WORKTREE_ROOT>/.trae/`).
5. Deliver to user chat: summary buckets count, Section 1 (TO IMPLEMENT) sorted by severity, Section 2 (DRAFT RESPONSES) English polite non-argumentative, Section 3 DISCUSSION PENDING USER, Section 4 NIT optional, Section 5 RESOLVED SILENTLY.
6. Aggregated implementation plan as atomic commits batches.
7. If user says: implement → apply fixes in worktree.
8. If user says: post replies → run the command carried by each Section-2/3 entry: `gh api repos/<OWNER>/<REPO>/pulls/<N>/comments/<COMMENT_ID>/replies -f body='…'` for an inline comment, or `gh api repos/<OWNER>/<REPO>/issues/<N>/comments -f body='…'` for a PR-level one. There is no `gh pr reply` command. Never auto-post without that explicit instruction.
**Syntax examples:**
```
/che-pr-comments https://github.com/myorg/myrepo/pull/42
```

---

## `/che-ci-fix <ACTIONS_RUN_URL_or_PR_URL>`

**What it does:** Diagnoses and fixes failing CI (GitHub Actions). Pulls failed jobs/steps, extracts error logs, classifies root cause (build / lint / typecheck / deterministic-test / flaky / dependency-lockfile / CI-YAML-script / migration / INFRA-EXTERNAL — do not code). Proposes minimal fix plan per job. User approves plan → implements fixes in worktree locally → pushes. For INFRA/EXTERNAL (secrets rotated, GitHub outage, npm registry 5xx): stops and reports to user without touching code.
**When to invoke:** CI goes red on a PR or Actions run and you want a diagnosis + fix.
**Agent action:**
1. Invoke `che-ci-fixer` skill.
2. Preflight: `gh auth status` OK; worktree path confirmed (ASK if missing).
3. Pull failing jobs / steps via `gh run view` / `gh pr checks`.
4. For each failed step: pull logs → classify into R1-R9 categories (R9: intentional AC/spec changed → fix tests, not code; user confirm required).
5. Fix plan per job, grouped by category. Present to user for APPROVAL before coding.
6. For R7 (infra/external): IMMEDIATELY report to user — NO code changes.
7. User-approved plan → implement minimal fixes in worktree. Verify local equivalents.
8. Ship via same conventional-commit rules: `fix(ci):`, `fix(lint):`, `fix(build):`, `chore(deps):`, `chore(ci):`.
9. Push branch → optionally rerun failed jobs.
**Syntax examples:**
```
/che-ci-fix https://github.com/myorg/myrepo/actions/runs/987654
/che-ci-fix https://github.com/myorg/myrepo/pull/42
```

---

## Product design skills

- [`che-product-ux`](skills/che-product-ux/SKILL.md)
- [`che-product-ui`](skills/che-product-ui/SKILL.md)

## `/che-design` <modo: A|B|C optional> [--path /abs/path/to/save.pen] [--palette #HEX1,#HEX2] [--tone "Tone of Voice"]

## Alias: `/che-figma`

**What it does:** Full design che: 3 modes. (A) Social Media: 6 creatives (Feed/Stories/Reels) + professional copy + IA generated images + 2× PNG export. (B) UI/UX Feature: wireframes → high-fidelity → dev-spec (exportable Tailwind tokens); see [Mode B in the design skill](skills/che-social-ui-designer/SKILL.md) for reuse and token rules. (C) Atomic Design System: Tailwind tokens ↔ variables (Light/Dark mode) + 12 components (Button/Card/Input etc.) 4 variants + CSS/JSON/Tailwind export. Uses **local** `mcp_open-pencil` MCP (140+ tools equivalent to Figma desktop).
**When to invoke:** You want professional production-ready designs right from here: social media creatives with copy, product screens, or an atomic design system synced with Tailwind.
**Agent action (MANDATORY PREFLIGHT if parameters are missing):**
1. Invoke **`che-social-ui-designer`** skill IMMEDIATELY.
2. Preflight question #1 (if `--mode` omitted): "Which mode? A) Social Media / B) UI-UX / C) Design System" (AskUserQuestion 1 question, 3 options).
3. Preflight question #2 (equivalent to "which figma project to work on", user-asked): which ABSOLUTE path to save the design file (`.pen` = OpenPencil / Figma-equivalent). Default is the Che-scoped durable designs folder inside the BOUND worktree's shared workspace: `${CHE_WORKSPACE_SHARED}/designs/<mode>-<slug>-YYYYMMDD.pen`. If the session is not yet bound, use the user Che home designs subfolder: `"${CHE_HOME:-${HOME}/.che-ai}/designs/<mode>-<slug>-YYYYMMDD.pen"`.
4. Preflight question #3 (if missing): palette / typography / tone of voice (copy).
5. Skill executes selected mode §A/B/C with fail-fast + WCAG AA quality gates.
6. Final delivery always with: 2× PNG exported files / tokens / source `.pen` + ONE SINGLE offer to deep-dive (§18 contracts).

**Syntax examples:**
```
/che-design A                                # Full Social Media batch (2 feed + 2 stories + 2 reels templates + copy + images)
/che-design B --path /home/laion/designs/dashboard-creator.pen  # UI-UX dashboard feature
/che-design C --palette "#6D28D9,#F59E0B,#111827,#F9FAFB" --tone "Minimalist luxury"
/che-figma A slug:"UK-festival-launch"   # same alias
```

---

## Relationship between commands and skills (UPDATED)

| Command | Primary skill invoked |
|---|---|
| `/che-spec` | `che-spec` (5 input sources: existing / ticket URL / legacy PRD path / brief description / `che-context` dossier; YAML frontmatter + 7 canonical sections; Approved gate; saves DURABLE workspace-shared; standalone or automatically invoked by SM §0.5 in /che-act) |
| `/che-act` | `che-act` (§0.5 auto-invokes che-spec if no Approved SPEC; auto-detects serial vs parallel; falls back to serial if any precondition fails) |
| `/che-parallel` | `che-act` → `che-executor-dispatcher` (explicit parallel; ERROR if cannot parallelise; no serial fallback) |
| `/che-ship` | `che-ship` (commits → push → DRAFT PR → assign) |
| `/che-fix` | `che-debugger-bugfix` (scientific debug loop, different from features) |
| `/che-review` | `che-code-review` (HIGH / CRITICAL + scope only) |
| `/che-explain` | `che-explain` (didactic explainer for PR / ticket / branch — Mermaid diagrams, default simple and `--deep` technical, NO verdict) |
| `/che-context` | `che-context` (durable contextualisation dossier BEFORE a SPEC: ask, outcome, blast radius, constraints, dependencies, risks, open questions + handoff. Feeds `/che-spec` source E. No gate, no SPEC, no verdict) |
| `/che-manual-test` | `che-manual-test-executor` (Chrome DevTools MCP for UI + terminal for HTTP/API, contract-driven steps with screenshot/video/console/network evidence + report. Gate: `che manual-plan validate`. MANDATORY setup approval gate + capability probe.) |
| `/che-manual-plan` | `che-manual-plan` (creates or updates `manual_test_plan.md` in the executable-contract format via `che manual-plan sync`; `che manual-plan validate` is the gate. Feeds /che-manual-test and /che-manual-verification.) |
| `/che-manual-verification` | `che-manual-verification` (writes a plain-language verification guide for a non-technical person: what changed, local/preview/deployed steps, evidence checklist. WRITES only — never executes, never a verdict.) |
| `/che-pr-comments` | `che-pr-comments` (triage, implementation plan, reply drafts) |
| `/che-ci-fix` | `che-ci-fixer` (classify CI failure + minimal fix) |
| `/che-design` | `che-social-ui-designer` (3 modes: Social Media / UI-UX / Design System — local open-pencil Figma-equivalent MCP) |
| `/che-status` | Reads `task_graph.md` directly, no skill invocation needed |
| `/che-skip` | Updates `decisions.log.jsonl` + `task_graph.md`; tells SM to treat gate as passed |
| `/che-decisions` | Reads `decisions.log.jsonl` |
| `/che-summary` | Uses SM logic to generate interim final_summary |
| `/che-abort` | SM writes ABORTED metadata |
| `/che-config` | `che_core.cli config` |
| `/che-export` | `portability.py` logic | Exports project durable data (L2+L3) to a portable archive. |
| `/che-import` | `portability.py` logic | Imports project durable data from archive. |

---

## `/che-config [--lang-chat=...] [--lang-docs=...] [--lang-report=...] [--pt-check=...]`
**What it does:** Sets configuration flags for the current session, such as chat language, documentation language, and Portuguese text detection. Flags are stored in the Level 1 registry.
**When to invoke:** When you want to change the agent's behavior regarding language or security hooks for the current session.
**Agent action:**
1. Resolve `WORKTREE_ROOT` and `SESSION_ID`.
2. Execute: `python3 -m che_core.cli config "$SESSION_ID" "$WORKTREE_ROOT" ...`.
3. Report the updated configuration to the user.

---

## `/che-export <worktree> [output_file]`
**What it does:** Exports the perennial knowledge of the current project (L2 Project Metadata + L3 Worktree Shared Strategy) to a portable `.tar.gz` archive. Excludes ephemeral session data (L4).
**When to invoke:** When you want to port a project's architecture, specs, and business context to another machine or backup.
**Agent action:**
1. Resolve `WORKTREE_ROOT`.
2. Determine `output` path (default: `$HOME/che-export-<project-slug>.tar.gz`).
3. Execute: `python3 -m che_core.cli export "$WORKTREE_ROOT" "$OUTPUT_PATH"`.
4. Report success and file location to the user.

---

## `/che-import <archive_path>`
**What it does:** Imports a previously exported Che project archive. Recreates the L2 and L3 structures on the new machine.
**When to invoke:** When you receive a Che archive and want to set it up in your local environment.
**Agent action:**
1. Execute: `python3 -m che_core.cli import "$PATH"`. The legacy `--workspace` flag is accepted but **deprecated and ignored** — the slug comes from the archive.
2. Resolve naming conflicts by appending `--import-YYYYMMDD-HHMM` to slugs if they already exist.
3. Parse JSON response and report the new slugs and directories to the user.

---

## Rules for the AGENT when user issues a command

1. **Worktree check FIRST.** If `/che-*` is called but worktree is not yet confirmed → **ASK FOR WORKTREE before executing anything else.** Even if the command is just `/che-status`. EXCEPTION: `/che-spec` runs preflight binding if none exists (auto-creates Level 1+2).
2. **English for files, Portuguese for chat.** The reports printed to the user (status, decisions, warnings) are in Portuguese (as per user preference). The files written to disk are in English.
3. **Do NOT invent new commands.** Only those listed above, plus any repo-local commands already defined per-worktree.
4. **Logging.** Every command execution results in a new entry to `session.md` under `$CHE_SESSION_DIR/` (resolved via `che compute_paths` contract; NEVER inside the Che checkout nested inside a user worktree, e.g. `worktree/.che-ai/` or legacy `worktree/.trae/` — §19.1 MORATORIUM).
5. **SPEC GATE precedence order for planning:**
   - Standalone `/che-spec` = document only (no scope-capture / dev), runs before che-act.
   - `/che-act` = SM §0.5 auto-calls che-spec IF no Approved SPEC exists, passing user input args (ticket/prd/desc); Approved releases scope-capture.
