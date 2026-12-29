---
name: "che-yolo"
description: "End-to-end autonomous delivery with two entry points. Entry A: an Approved SPEC. Entry B: a che-context dossier — YOLO generates the SPEC accepting all defaults, creates the worktree and approves it. Then che-act with REVIEW_MODE=FINAL (one vertical slice = one commit), the manual test plan gate, che-ship with all 5 executable gates enforced (which posts a publishable-SPEC comment on the PR), manual test execution with a detailed PR comment and attached evidence, a bounded post-PR code-review fix loop, a green-CI gate and PR ready-for-review. Stops and hands back to the human on any gate block, failed AC, failed app setup, missing capability, or when the review loop exhausts its budget. Never merges."
---

# Che — YOLO (end-to-end autonomous delivery)

> What this is: one command that takes either a `che-context` dossier or an Approved SPEC to a PR
> marked ready for review.
> Why it matters: it removes the pauses that ask a human to say "continue", not the checks that
> stop a bad change. Read next: `che-act`, `che-ship`, `che-code-review`,
> `che-manual-test-executor`. Confidence: high on the phase order (each phase is an existing, tested
> skill); the evidence upload relies on `gh pr comment --attach`, which requires gh ≥ 2.99.0.

> **SHARED REFERENCES (CANONICAL — DO NOT DUPLICATE body here):**
> - Implementation loop, slice commits, review modes: `che-act` skill
> - Ship gates 0.9.1→0.9.5, commits, push, DRAFT PR, SPEC comment: `che-ship` skill
> - Executable test contracts: `che-manual-plan` skill + `che manual-plan` CLI
> - Execution and evidence: `che-manual-test-executor` skill
> - Post-PR review and severities: `che-code-review` skill (Mode A — PR URL)
> - Storage boundary and paths: `contracts/path-canonicity-che.md`

## 0. Two entry points, one human gate

**Entry:** a `che-context` dossier (Mode B) **or** an Approved SPEC (Mode A). **Exit:** a report that
says "your turn".
Everything between those two points runs without asking the user to approve a plan, a commit, or a
setup command.

YOLO never lowers a quality bar. It only removes pauses. The table is the whole contract:

| Decision | Normal command | Under YOLO |
| --- | --- | --- |
| SPEC generation (Mode B) | human `/che-spec` | auto-generated with all defaults, dossier as source E |
| SPEC approval | human | Mode A: **REQUIRED before start**. Mode B: authorised by the user's entry instruction |
| Worktree (Mode B) | human | auto-created with `che worktree add` |
| Task graph approval | human | auto-approved only if the structural checks pass |
| Per-slice review | `REVIEW_MODE=INCREMENTAL` | `REVIEW_MODE=FINAL` |
| Commit plan | human | auto-approved after the blacklist + secret scan |
| Manual test setup | human | auto-run; failure stops the run |
| Ship gates 0.9.1→0.9.5 | enforced | **enforced, never bypassed** |
| Post-PR code review | human | auto-run, fixes findings, bounded to 2 iterations |
| Mark PR ready for review | human | automatic, and only when the review loop is clean, CI is green and every AC is PASS or HUMAN_REQUIRED |
| Merge | never | **never** |

Record the contract once, before the first write:

```bash
che decision_append "$WORKTREE_ROOT" "YOLO_START" "entry=${ENTRY_MODE} spec=${SPEC_PATH} review_mode=FINAL qa=${QA_PROFILE} max_slices=${MAX_SLICES} max_review_iters=2 user_optin=explicit"
```

**Phase-boundary digest (mandatory).** On entering each phase and again when it closes, emit the
**Digest** — the six-field shape defined in the root `AGENTS.md` ("Agent Output Contract"): status ·
needs-you · ≤3 key changes · shape (table/Mermaid once ≥3 things are compared) · confidence · next.
It is the managerial read-out the human keeps up with between phases; operator detail belongs under it,
never instead of it. The digest carries **at most one decision**; if a phase needs none, `Needs you`
reads `none`. Each phase below states the single thing its digest must settle.

## 0.1 Preconditions (fail fast — never guess)

1. Resolve the **entry mode** first — it decides everything below:
   - `context=<path>` argument, or no `spec=` but a fresh dossier under
     `$CHE_WORKSPACE_SHARED/context/**/*.md` → **Mode B**, run §0.1b now, then continue here.
   - `spec=<path>` argument, or no argument but an Approved SPEC under
     `$CHE_WORKSPACE_SHARED/specs/**/*.md` → **Mode A**; continue with step 2.
2. `WORKTREE_ROOT` and `PROJECT_SLUG` confirmed by the user. Missing → ASK. Never infer the worktree
   from the current directory.
3. `SESSION_ID` resolved, then the storage preflight:

```bash
che compute_paths "$WORKTREE_ROOT" "$SESSION_ID" --cwd "$PWD"
che ensure_dirs "$WORKTREE_ROOT" "$SESSION_ID" --cwd "$PWD"
che assert_outside_worktree "$CHE_SESSION_DIR" "$WORKTREE_ROOT" --label "CHE_SESSION_DIR (yolo evidence)"
```

   Read the printed `KEY=VALUE` pairs and keep them in context. Do **not** use `eval` or `export`:
   on PowerShell the equivalent is `$env:KEY = "value"`.
4. **SPEC status.** Resolve `SPEC_PATH` from the argument, else the newest file under
   `$CHE_WORKSPACE_SHARED/specs/**/*.md`. Run `che spec validate "$SPEC_PATH" --json` and read the
   frontmatter `status`. In Mode A anything other than `Approved` → **STOP** and offer `/che-spec`
   (this is the only place Mode A refuses to proceed autonomously). In Mode B this only re-validates
   the SPEC already approved in §0.1b.
5. `gh auth status` succeeds, and `gh pr comment --help` lists `--attach`. The flag ships in gh ≥ 2.99.0;
   if it is missing, **STOP** and ask the user to upgrade `gh` — the §0.6 evidence path depends on it.
6. Capability probe: one read-only `list_pages` call (browser) and `git --version` (terminal). Record
   the result; a missing browser degrades `ui` ACs to `BLOCKED`, it does not crash the run.
7. Branch is not the default branch. On the default branch → STOP and ask for a feature branch.

### 0.1b Mode B — start from a `che-context` dossier

The dossier already carries the blast radius, constraints, risks and answered questions. Turn it into
an Approved SPEC without a human in the loop, then hand over to Mode A:

1. **Generate the SPEC** with `che-spec`, the dossier as input source E, every default accepted and no
   question echoed back to the user. Write it to its canonical path under
   `$CHE_WORKSPACE_SHARED/specs/`.
2. **Create the worktree** (the user's "crie uma worktree"):

```bash
che worktree add <repo-path> --project "$PROJECT_SLUG" --name "$SLUG"
```

   Resolve `WORKTREE_ROOT` from the command output; never build it by hand. If a worktree for `$SLUG`
   already exists, reuse it — the command is idempotent.
3. **Approve the SPEC.** This is the one, narrow exception to "YOLO never approves a SPEC": the user's
   entry instruction *is* the approval. Set the frontmatter `status: Approved` and `approved_at`, and
   record it explicitly — never silently:

```bash
che decision_append "$WORKTREE_ROOT" "YOLO_SPEC_AUTOGEN" "spec=${SPEC_PATH} source=dossier approved_by=user_entry_instruction"
```

4. Continue with §0.1 step 2.

## 0.2 Phase A — Implement (`che-act`, REVIEW_MODE=FINAL)

> **Digest.** Entry: what this phase builds and how many slices it plans. Close: slices done · commits ·
> tests green — or the stop reason. Needs you: `none` unless a slice or `che-pair` stopped the run.

Invoke `che-act` with `SPEC_PATH`, `WORKTREE_ROOT`, `PROJECT_SLUG`, `SLUG`, and
`REVIEW_MODE=FINAL` (persisted in `task_graph.md` and via `REVIEW_MODE_SET`).

Auto-answer the interactive gates **only** when the structural checks pass:

| Gate | Auto-answer | Condition to auto-answer |
| --- | --- | --- |
| Task graph approval (§1.2) | `A` | F0 is row T1, every task touches ≥2 layers or has `-H-OVERRIDE-`, no horizontal stack |
| Test spec smoke (§1.5) | `A` | 5 mandatory bullets present |
| Slice review (§2.2.2) | skip | `REVIEW_MODE=FINAL` — the gate does not fire |
| `che-pair` per slice | opt-in — default **OFF** | runs only when `PAIR_REVIEW=ON` or the slice is high-risk (security/PII/RLS/migration, or ≥10 files); when it runs, only CRITICAL/HIGH with a citation block. See che-act §2.2 |

Slice discipline is unchanged: **one vertical slice = one commit**, tests in the same commit,
`che test-lock` honoured when `TEST_FREEZE=ON`, no planning artifact staged.

Stop Phase A immediately when: a slice fails its tests twice, `che-pair` reports a CRITICAL, the
slice would leave the TASK ENVELOPE blast radius, or the slice count exceeds `MAX_SLICES` (default 8).
Log and hand back — do not "push through" a red slice.

## 0.3 Phase B — Manual test plan gate

> **Digest.** Whether the plan validates (exit code), and if not, which `MP-` failures forced the single
> repair. Needs you: `none`, or `the plan cannot be executed` when the second validation fails.

The plan is a contract, not prose. It must exist and validate **before** ship, because the PR body
quotes it.

```bash
che manual-plan sync "$WORKTREE_ROOT"
che manual-plan validate "$PLAN_PATH"
```

- Exit 0 → continue.
- Failure → invoke `che-manual-plan` once to fill the missing executable blocks, then re-validate.
- Second failure → **STOP**. A plan that cannot be executed is a planning defect, not a reason to
  improvise the test run.

## 0.4 Phase C — Ship (`che-ship`)

> **Digest.** The five gate verdicts as a table (scope · review · compliance · qa · domain) plus the PR
> URL. Needs you: `none` unless a gate returned 🔴 — then the gate id and its report path.

Invoke `che-ship` with `WORKTREE_ROOT`, `PROJECT_SLUG`, `SLUG` and the QA profile.

- Auto-approve the numbered commit plan. Before that approval, the blacklist and secret scans still
  run; a hit blocks.
- Gates 0.9.1→0.9.5 run in their canonical order. **YOLO adds no bypass.** Any 🔴 verdict stops the
  run and hands back with the report path.
- Capture `PR_URL` from the created DRAFT PR. If the user explicitly requested a gh-stack in this
  session, capture every layer PR bottom-up and treat the **top** layer as the evidence target.
  Otherwise there is exactly one PR.
- `che-ship` also posts the **publishable-SPEC comment** on the new PR (see `che-ship` §4). YOLO does
  not post it again — the SPEC comment and the manual-test comment are the two PR comments this run
  produces.

Log each completed phase:

```bash
che decision_append "$WORKTREE_ROOT" "YOLO_PHASE_DONE" "phase=ship pr=${PR_URL} qa=${QA_PROFILE}"
```

## 0.5 Phase D — Execute the plan (`che-manual-test-executor`)

> **Digest.** The AC verdict counts as a table (pass · partial · fail · blocked) and which ACs blocked.
> Needs you: `none` unless an AC is `FAIL` or `BLOCKED`.

Invoke the executor with `WORKTREE_ROOT` and `PLAN_PATH`.

- Auto-approve the setup gate (option A). Setup failure → **STOP** and report the command plus the
  last 20 lines; do not invent a base URL.
- Every AC gets a verdict: `PASS`, `PARTIAL`, `FAIL`, `BLOCKED`. Never promote `BLOCKED` to `PASS`.
- Evidence goes to `$CHE_SESSION_DIR/qa/evidence/...` via `che output_path` — never inside the
  worktree, never committed.

## 0.6 Phase E — Publish the manual-test execution comment

> **Digest.** Whether the evidence comment was posted, with how many attached media and inline text
> blocks — or why the phase was skipped. Needs you: `none`.

**Eligibility (all must hold):** every AC is `PASS`, or `PARTIAL` whose only gap is a `manual` step
reported as `HUMAN_REQUIRED`. Any `FAIL` or `BLOCKED` → skip this phase and go to §0.9 with the
blocker list. A PR is never marked ready on unverified behaviour.

1. **Build the comment — what *and* how.** One row per AC. A verdict alone is not a report: state what
   was observed and the lane plus the steps that proved it.

```markdown
## 🧪 Manual test execution — <slug>
**Plan:** <PLAN_ID> · **Overall:** <PASS | PARTIAL | FAIL | BLOCKED>
**ACs:** <p> pass · <q> partial · <f> fail · <b> blocked

| AC | What was verified | How (lane · steps) | Verdict | Evidence |
| --- | --- | --- | --- | --- |
| AC-1 | <behaviour observed> | api · GET /x → 200 | PASS | [screenshot](<attachment URL>) · api-1.json below |
```

2. **Attach media; paste text inline.** `gh pr comment --attach` (gh ≥ 2.99.0) uploads **images and
   videos only** — `png, jpg, jpeg, gif, webp, svg, mp4, mov, webm`, cap 10 MB. Every other type (zip,
   json, log, csv, pdf, txt) is rejected locally by `gh`, and the GitHub upload API refuses it too, so a
   non-media file simply cannot be attached. The evidence therefore splits by kind:

   - **Screenshots and screen recordings** → one `--attach` per file. `gh` uploads it to GitHub's own
     attachment store — the same store the browser drag-and-drop uses — and rewrites the matching
     reference in the body into the hosted URL. No release, no tag, no branch.

```bash
gh pr comment "$PR_URL" --body-file "$EVIDENCE_COMMENT" \
  --attach "$EVIDENCE_DIR/ui-1.png"
```

   - **Text evidence** (JSON response, log excerpt, CSV, SQL output) → paste it into the comment body as
     a fenced code block, trimmed to the lines that prove the AC. It lives in the PR itself: no local
     path, no commit, no attachment.

~~~markdown
<details><summary>api-1.json — GET /x → 200</summary>

```json
{"status": 200, "id": "abc"}
```
</details>
~~~

   Hosted URLs resolve for anyone with repository access — public and private alike; private files
   inherit the repository's permissions. If media is too large or rejected, say so in chat and drop only
   that row's link — never fall back to a local path.

3. **Hard rule — no local path ever reaches GitHub.** The comment, the PR body and every review comment
   may reference **only** repository paths, attachment URLs returned by `gh`, or inline text pasted into
   the comment itself. A path on the operator's machine is passed to `gh` as an argument at most; it is
   never written into anything posted to GitHub. If a piece of evidence is neither in the repository nor
   attachable, it is described in chat only.

```bash
che decision_append "$WORKTREE_ROOT" "YOLO_EVIDENCE" "pr=${PR_URL} acs_total=${N} pass=${P} partial=${Q} fail=${F} blocked=${B} attachments=${ATTACH:-none}"
```

## 0.7 Phase F — Post-PR code-review fix loop (bounded)

> **Digest.** Iteration count and the residual CRITICAL/HIGH findings. Needs you: `none` when the loop
> ends clean; the residual findings to triage when the iteration budget is exhausted.

The PR exists as a DRAFT. Review it the way a reviewer would and drive it to a clean state **before**
any human is asked to look. Invoke the `che-code-review` skill in **Mode A (PR URL)**.

Repeat, at most **2 iterations** (`MAX_REVIEW_ITERS`, default 2):

1. Run `che-code-review` on `<PR_URL>` and collect the findings by severity.
2. **Clean?** Zero CRITICAL and zero HIGH → stop the loop and go to §0.8.
3. **Otherwise** fix **every** actionable finding, commit the fix (conventional types), push, and log
   the iteration:

```bash
che decision_append "$WORKTREE_ROOT" "YOLO_REVIEW_ITER" "i=${I} critical=${C} high=${H} pushed=true"
```

**End of loop:** clean → §0.8. Reached 2 iterations with CRITICAL or HIGH still open → **STOP** and
call the user with the residual findings and the report path. Never push a 3rd iteration, never lower
the threshold, never dismiss a finding to escape the loop.

## 0.8 Phase G — Green-CI gate and mark the PR ready

> **Digest.** CI state (green · pending · failing) and PR state (DRAFT · ready). Needs you: `none`, or
> the failing check plus its run URL when CI is red.

**Eligibility (all must hold):** the §0.7 loop ended clean; every AC is `PASS`, or `PARTIAL` whose only
gap is a `manual` step reported as `HUMAN_REQUIRED`; and CI is green.

```bash
gh pr checks "$PR_URL"
```

- **All checks pass** → mark ready. If the user explicitly requested a gh-stack, mark every layer
  bottom-up; otherwise mark the single PR:

```bash
gh pr ready "$PR_URL"
```

- **Checks pending** → wait and re-check, reporting the run URLs; a pending PR is never marked ready.
- **Checks failing** → **STOP** and report the failing check, its run URL and the log tail. The PR
  stays DRAFT: a red check is a blocker, not a pause.

```bash
che decision_append "$WORKTREE_ROOT" "YOLO_READY" "pr=${PR_URL} ci=green review_iters=${I}"
```

## 0.9 Phase H — Report and hand back

> **Digest.** The report block below *is* the final digest — emit it once; do not add a second summary.
> Needs you: already the `Your turn` row.

Always the last step, whether the run completed or stopped. One block, no diff dump:

```markdown
| YOLO | <COMPLETE | STOPPED at phase X> |
| SPEC | <path> — Approved |
| Slices | <n> implemented · <m> commits |
| PR | <PR_URL> — <DRAFT | READY FOR REVIEW> |
| Gates | scope <score> · review <0C/xH> · compliance <0C/0H> · qa <profile/status> · domain <slug/skipped> |
| Review loop | <i> iteration(s) · final <0C / 0H> |
| Test plan | <p> PASS · <q> PARTIAL · <f> FAIL · <b> BLOCKED |
| Evidence | <comment URL · <n> attached media · text evidence inline> |
| Blockers | <1 line each, or "none"> |
| Your turn | <the single decision you must make next> |
```

Close with `che decision_append "$WORKTREE_ROOT" "YOLO_COMPLETE" "status=<COMPLETE|STOPPED> phase=<X> pr=<URL>"`.

## 1. Stop conditions (YOLO ends, human is called)

| Condition | Phase | What the report must contain |
| --- | --- | --- |
| SPEC missing, Draft or invalid | A | The `che spec validate` failures + the `/che-spec` offer |
| Structural task-graph violation (F0, vertical slicing, horizontal stack) | A | The offending rows |
| Slice red twice, `che-pair` CRITICAL, blast-radius breach | A | Slice id, test output tail, files |
| `MAX_SLICES` exceeded | A | Actual count and the split proposal |
| Manual plan invalid after one repair | B | The `MP-` failures |
| Any ship gate 🔴 | C | Gate id, report path, top findings |
| Push / PR creation failure | C | Command, exit code, remote message |
| App setup failure | D | Command and the last 20 lines |
| Any AC `FAIL` or `BLOCKED` | D | AC ids and evidence kinds |
| Review loop exhausted (2 iterations, CRITICAL/HIGH still open) | F | Residual findings + report path |
| CI red after the review loop | G | Failing check + run URL + log tail |

## 2. What YOLO never does

- Never approves or edits a SPEC — **except** the single Mode B case (§0.1b), where the user's entry
  instruction authorises it and the event is logged as `YOLO_SPEC_AUTOGEN`.
- Never writes a local absolute path into anything posted to GitHub (PR body, comments, reviews) —
  repository paths and `--attach` URLs only.
- Never creates a release or a tag to carry evidence — media rides on `gh pr comment --attach`, and text
  evidence is pasted inline into the comment.
- Never attaches a non-media file — `--attach` accepts images and videos only; JSON, logs, CSV and PDFs
  go inline in the comment body, never committed and never named by a local path.
- Never skips, softens or overrides a ship gate, a secret scan, or the worktree binding check.
- Never merges, force-pushes, or rewrites existing slice commits.
- Never runs more than 2 review iterations, and never marks a PR ready with an open CRITICAL/HIGH, a
  `FAIL` or `BLOCKED` AC, or a red or pending CI.
- Never commits evidence, reports, specs, task graphs or decision logs into the repository.
- Never invents a test result, a URL, or a capability it could not probe.

## 3. Windows and shell portability

- Only `che`, `gh` and `git` are required. No `grep`, `sed`, `awk`, `date`, `tee` or `find` in any
  command — the same instructions run in PowerShell, CMD, bash and zsh.
- Resolve every path with `che output_path` / `che compute_paths`; never concatenate path separators
  by hand.
- Environment variables: `export` on bash/zsh, `$env:NAME = "value"` on PowerShell. Never `eval`.
- Browser evidence needs the Chrome DevTools MCP. Without it, `ui` ACs are `BLOCKED` (reported, never
  guessed) and §0.6 is skipped.
- `gh pr comment --attach`, `gh pr ready`, `git push` and `che` behave identically on Windows; no
  POSIX-only flag is used. `--attach` needs gh ≥ 2.99.0 — the §0.1 probe fails the run early if it is
  absent rather than silently dropping evidence.
