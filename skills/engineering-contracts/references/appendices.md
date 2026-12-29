# ENGINEERING CONTRACTS — APPENDICES (reference)

> Pure lookup material, extracted from `SKILL.md` so the operational rules load lean.
> Read the appendix you need, when you need it:
> **A** conflict arbitration · **B** conventional commits · **C** gh-stack workflow · **D** Ousterhout design quick-ref.

---

## Appendix A — Hard Conflict Resolution Table (CANONICAL)

If you face a trade-off where two rules seem to pull opposite directions:

| Conflict | Winner | Rationale |
|---|---|---|
| KISS (§1) vs Functional Composition (§8) | KISS | Reduce complexity even if a "beautiful" composition is possible. |
| YAGNI (§1) vs Extensibility pattern (§8) | YAGNI | Don't build extension hooks today just because. |
| New abstraction vs Reuse (§3 + §4) | Reuse | Wrap/extend existing; only new abstraction as last resort. |
| DbC strictness (§6) vs KISS (§1) on a tiny 5-line internal helper | KISS | DbC is mandatory ONLY at public boundaries. Internal tiny helpers can be relaxed — but never safety. |
| Pure function (§8) vs performance — hot loop needs mutation | Performance + decision.log entry | Mutability OK inside the core if measured faster. Log the trade-off. |
| TDD (§10) vs tiny bugfix of obvious typo | Either — but verify test exists or add one. | For 1-char typo fix: fine to patch, but ensure afterward a regression test exists for that path. |
| Security (§2) vs KISS | Security | Never trade security for simplicity. Simplify in a SAFER way. |
| Conventional Commits (§14) vs repo uses different commit format | Repo format (§3) | §3 says repo convention wins when defined. §14 is the DEFAULT when no convention exists. |
| Agile BDD smallest increment (§15) vs "I can add this extra nice-to-have in 2 lines" | BDD smallest (§15 = YAGNI in action) | DO NOT add. Nice-to-have = separate PR. Scope = scope. |
| Code Review Opt max 2 lines comment (§16) vs trade-off explanation | May do 3+ LINES ONLY with logged exception in decision.log | No log = violation. Usually a more clearly-named function is enough. |
| Supabase RLS default (§17) vs "table is tiny, public enum only" | RLS default (§17). Skip ONLY with TWO approvals: Non-Goals + decision.log user approval. | See §17 exceptions. |
| Worktree §19 binding vs "worktree B seems to have the code I want so let me just touch it" | §19 wins. ASK before switching. Never silent cross-worktree file ops. | AskUserQuestion. User confirms → §19.3 re-binding steps. |
| §21 External Connectors ONLY P1/P2 official vs "just 1 endpoint, I'll write 5 lines quick fetch" | §21 wins ABSOLUTELY. NEVER raw HTTP. If no MCP/CLI today → DO NOT integrate. Wait or open vendor issue. | If real life-or-death case → user VERBATIM EXPLICIT_OVERRIDE logged in decisions.log with detailed justification + expiry date to migrate to P1/P2. |

---

## Appendix B — Conventional Commits: Types + Regex + Examples (CANONICAL)

> This is the DEFAULT convention. If the repo defines another (Rule 3), REPO WINS.

### B.1 Syntax regex (strict)
```regex
/^(feat|fix|docs|style|refactor|test|chore|perf|build|ci|revert)(\([a-z0-9._-]+\))?: [a-z0-9][A-Za-z0-9 _.,'"()\/:@#=-]{0,88}$/
```
Rules:
- type: lowercase, one of the 11 below.
- scope: optional, lowercase with allowed separators `._-`, between parens.
- colon + space after type/scope.
- description: imperative, starts lowercase, max 88 characters (keep under 100 for terminal wrap). Max total line ≤ 100 chars.

### B.2 Types (11) + when to use each
| Type | Semantic version | When to use |
|---|---|---|
| `feat` | minor (x.y.z → x.Y.0) | New feature for the user. Shipped behaviour change ACs. |
| `fix` | patch (x.y.z → x.y.Z) | Bug fix for the user. Ex.: checkout double-click duplicate order, 500 on null. |
| `docs` | - | Documentation only changes: README, docs/, inline docstrings public APIs (docstring-only commits with no code change). |
| `style` | - | White-space, formatting (Biome/Prettier apply), missing semi-colons, quoting style change. NO code behaviour change. |
| `refactor` | - | Code change that NEITHER fixes a bug NOR adds a feature. Rename, extract fn, simplify, dead-code-remove. Behaviour preserved. |
| `test` | - | Adding missing tests or correcting existing tests. |
| `chore` | - | Updating grunt tasks etc; no production code change. Dependency bumps (lockfile) without behaviour change, tooling config, CI scripts (if trivial; complex CI = `ci`). |
| `perf` | patch | Code change that improves performance (ex: hot path cache, O(n²)→O(n)). |
| `build` | - | Changes that affect the build system or external dependencies (ex: Vite/tsconfig major change, Webpack config, Dockerfile build stage). |
| `ci` | - | Changes to CI configuration files and scripts (ex: GitHub Actions, CircleCI config YAML, Nx workspace target changes). |
| `revert` | - | Reverts a previous commit. Convention: `revert: feat(payments): add apple pay` then in the body the commit hash being reverted. |

### B.3 Examples
```
feat(auth): add password hashing with argon2id
fix(checkout): prevent duplicate orders on retry (double click 500ms)
test(user): cover register endpoint with malformed email edge cases
perf(dashboard): cache organiser event list for 60s
refactor(checkout): extract tax calculation pure fn
build: upgrade next.js 15 → 16
ci: add typecheck step to platform nx job
docs: add architecture decision 7 — idempotency keys
chore(deps): bump stripe-sdk 18.4 → 18.5 (patch)
```

---

## Appendix C — gh-stack Workflow Reference (CANONICAL — new)

### C.1 What is `gh-stack`
`gh-stack` (https://github.com/github/gh-stack) = official gh CLI extension that:
1. Creates a chain/stack of DRAFT PRs each depending on the previous one (base branch hierarchy).
2. Updates PR bodies with "Depends on: #123 · Stacks against main" links so reviewers understand order.
3. Supports rebasing the whole stack when lower PRs get fixes.

### C.2 Preconditions to use gh-stack (che-act validates in planning)
1. **The user explicitly requested a stack in the current session.** This is the only trigger — task count, file count and diff size never activate it.
2. Tasks can be semantically grouped into "PR layers" (ex: PR1=types/contracts, PR2=service layer + unit tests, PR3=API + e2e tests).
3. Worktree is clean of uncommitted changes OUTSIDE the envelope (standard check).

### C.3 Stack planning (Scrum Master step — gh_stack_plan.md structure)
```
# GH STACK PLAN — <slug>
Status: DRAFT (approved by user: YYYY-MM-DD HH:MM)

| Order | PR# (placeholder) | Title conventional commit | Base branch | Head branch | Tasks/ACs covered | Approx files |
|---|---|---|---|---|---|---|
| 1 (bottom) | — | feat(contracts): add refund data model + enums | main | feat/refund-contracts | T1 (contracts), AC-1/2/3 | ≤6 |
| 2 | — | feat(payments): implement refund service with Stripe API | feat/refund-contracts | feat/refund-service | T2/T3 (service + unit tests), AC-4–9 | ≤14 |
| 3 (top) | — | feat(admin): refund dashboard UI + tRPC routes | feat/refund-service | feat/refund-admin-ui | T4 (UI), AC-10–13, smoke | ≤12 |

Notes:
- If PR2 needs a fix after review: fix on feat/refund-service, then `gh-stack rebase` auto-rebases PR3 on top of the new PR2 head.
- After PR1 merged to main: `gh-stack update` rebases PR2→main, PR3→new PR2.
```

### C.4 Standard gh-stack commands (che-ship reference)
```bash
# Install (1x per machine)
gh extension install github/gh-stack

# Create full stack after all local branches created + commits
gh-stack create --draft  # opens ALL PRs as DRAFT with dependency links in body

# Update stack after commit on a middle branch (rebase everything)
gh-stack rebase

# Check stack status
gh-stack status

# After PR1 merged → rebase remaining stack on main
gh-stack update --base main
```

### C.5 Che rules enforced on gh-stack
- Stack ALWAYS starts DRAFT. Single "ready for review" = user explicitly asks.
- Each individual PR passes CI individually (QA + light compliance per PR).
- If any PR in the stack has blast radius > 20 files → SM goes back to planning and re-breaks it.
- Body of each non-base PR MUST open with `Depends on: #<previous-pr-number>` (gh-stack does this automatically, but che validates).

---

## Appendix D — A Philosophy of Software Design (John Ousterhout — CANONICAL Quick-Ref)

> **Original source:** John Ousterhout, _A Philosophy of Software Design_, 2nd Ed. (2018, 2021).
> **Che integration map:**
> - **§1 No Accidental Complexity (hard rule above)** = foundation of first 3 chapters (complexity is greatest risk).
> - **che-scope-checker CHECK 5 (LEAN/YAGNI scanner)** = reads 13 RED FLAGS below + assigns Lean findings (with AC justification if needed).
> - **che-code-review (gate 0.9.2 in ship)** = each finding below that appears in the diff gains severity: **HIGH** (4 bold items below, break deep modules), **MEDIUM** (remaining 9).
> - **che-spec before writing code** = "Before You Code" checklist below mandatory if task ≥ 8 files.
> - **che-ship gate 0.9.2 before committing** = "Before You Commit" checklist below mandatory.

### D.1 13 COMPLEXITY RED FLAGS (any 1 = warning; 2+ in the same module = refactor before PR)

| # | Red flag | What it is | Severity in code-review |
|---|---|---|---|
| RF01 | **Shallow Module** | Large / complex `public` interface that delivers little useful functionality. E.g.: class with 12 public methods that just does simple CRUD on a table. | **HIGH** |
| RF02 | **Information Leakage** | Internal detail of a module appears OUTSIDE it. E.g.: consumers of `OrderService` have to know `order.discounts[0].raw_percent` instead of `order.totalAfterDiscounts()`. | **HIGH** |
| RF03 | **Pass-Through Method** | Method that does nothing except call another method with the same parameters (zero added value). Sign of a shallow layer. | **HIGH** |
| RF04 | **Overexposure / Temporal Decomposition** | Abstraction split by "time step-by-step" instead of by knowledge. E.g.: `OrderStep1Create`, `OrderStep2ValidateAddress`, `OrderStep3Charge` in separate classes (only the correct calling order exists — they are not independent modules). | **HIGH** |
| RF05 | **Repetition** | True duplication: same logic ≥ 3 places with ≥ 5 similar lines. Do not confuse with "accidentally similar" (those can stay). | MEDIUM |
| RF06 | **Special-General Mixture** | General code (e.g. `httpClient` helper) contains special case branches (`if url == "/checkout/payment"`) that only exist for 1 consumer. | MEDIUM |
| RF07 | **Conjoined Methods** | Two methods that are ALWAYS called together in the same order. If A always comes after B, they belong to the same method / same module. | MEDIUM |
| RF08 | **Comment Repeats Code** | Line comment `// increment counter` followed by `counter++`. If the comment just translates the code, delete it. | MEDIUM |
| RF09 | **Implementation Documentation Interface Doc** | Public function docstring talks about internal details ("calls Stripe API v1 with 30-char idempotency key") instead of the CONTRACT ("given PaymentIntent id, returns status + authorised amount"). | MEDIUM |
| RF10 | **Too Obscure / Hard to Guess** | Function or parameter name that you don't know what it does WITHOUT reading the body. E.g.: `process(obj, flag)` (flag = boolean 0/1, without enum). | MEDIUM |
| RF11 | **Hard to Extend** | To add 1 new valid case (e.g. new payment method, new status) you have to edit ≥ 4 different files and remember all places. | MEDIUM |
| RF12 | **Choice not Restriction** | API has 12 optional parameters and the consumer has to know the correct combination. Good modules RESTRICT the caller's choice space. | MEDIUM |
| RF13 | **Obvious / Easy gotcha** | Normal correct use of the module, but 1 default case if you forget → subtle bug (e.g. `client.send(data)` — if caller doesn't call `client.init()` once before → silently fails in production, no warning in dev). | MEDIUM |

### D.2 15 DESIGN PRINCIPLES FROM THE BOOK (apply in order)

1. **Complexity is the Greatest Enemy.** Greatest risk in software = complexity, not isolated bugs. Complexity grows exponentially with size.
2. **Make Deep Modules.** The best module = **small simple public interface** that delivers **large amount of functionality / hides A LOT of complexity.** Good ≠ small. Good = low ratio (interface / functionality).
3. **Abstraction = Eliminate Everything Obvious + Preserve Everything Important.** When you abstract, you remove everything that is obvious (caller doesn't need to know) and leave visible only what is ESSENTIAL to use it well.
4. **Modules Should be Deep, not Shallow.** Shallow = many files, little complexity reduction. Deep = fewer files, each removes much pain from the rest of the system.
5. **Information Hiding + Information Leakage are opposites.** Hiding = internal detail exists in only 1 place and no one knows. Leakage = internal detail appears in ≥ 2 places (any change is now multiple).
6. **General-Purpose modules are deeper than Special-Purpose ones.** When in doubt between making a "generic module with special case in 1 place" vs "specialised", choose generic (greater depth in the long run).
7. **Different Layer, Different Abstraction.** Layers should have DIFFERENT ABSTRACTIONS. If HTTP layer repeats exactly the same fields/parameters as Service layer → it's pass-through → shallow → throw it away.
8. **Pull Complexity Downwards.** Whenever possible, move complexity INSIDE the module (below) and leave the interface (above) simpler. DO NOT make the caller handle module special cases.
9. **Better Together than Apart.** If two pieces of code share state / are always used together / one makes no sense without the other → THEY BELONG TO THE SAME MODULE.
10. **Define Errors out of Existence.** Best error handling = design the interface so the error CANNOT exist / does not need to be handled by the caller. E.g.: return semantic `Option<T>`/`null` instead of throwing exception.
11. **Design it Twice.** For non-obvious architectural decisions, draw 2 COMPLETELY DIFFERENT approaches on paper (5-10 lines each), compare trade-offs, only then choose. Avoid first-idea bias.
12. **Comments Should Describe Things that aren't Obvious from Code.** Commenting is NOT "documenting". Good comment = explains INTENT, CONTEXT, WHY, SPECIAL CASE THAT DOES NOT APPEAR IN CODE. Bad comment = translates syntax.
13. **Write Comments First.** Write the public docstring / intent comments first, ONLY THEN write the code body. If you cannot explain it without writing the code → bad design.
14. **Incremental / Agile Development Works for Design Too.** No need to design everything on day 1. Write first version → find accidental complexity → refactor to become deeper → repeat.
15. **Consistency Reduces Cognitive Load.** Same names, same error patterns, same return formats everywhere. Power of predictability = complexity reduction.

### D.3 CHECKLIST BEFORE YOU CODE (mandatory if task ≥ 8 files / ≥ 300 lines)

```
□ (1) Do I understand WHICH ESSENTIAL complexity this module solves?
□ (2) Have I checked if an EXISTING MODULE exists that solves 80%+? (Rule 4 REUSE BEFORE CREATE)
□ (3) Did I design the PUBLIC INTERFACE FIRST (before the body)? Is it SMALLER than the expected body?
□ (4) Does the public interface NOT leak internal details (storage, framework used, data structure)?
□ (5) Are there AT LEAST 2 different use cases for this abstraction today? (if 1 = reconsider — it might be shallow)
□ (6) Did I DEFINE ERRORS OUT OF EXISTENCE where I could? (return Option instead of throw, etc.)
□ (7) Is function/parameter name = obvious without reading the body? (if not = rename)
□ (8) Does public comment / docstring describe CONTRACT (what it does, input, output, side effects), NOT implementation?
□ (9) Was complexity PULLED INSIDE the module (caller doesn't know about special cases)?
```

### D.4 CHECKLIST BEFORE YOU COMMIT (mandatory before `/che-ship`)

```
□ (1) None of the 13 RED FLAGS (D.1) appear IN THE DIFF I'm about to commit?
      → If RF01, RF02, RF03, RF04 appear: HIGH severity in code-review (≤ 2 HIGHs with 0 CRITICAL = auto-fix in ship; >2 HIGHs = stop and refactor first).
□ (2) Does each new module / class have a small PUBLIC interface compared to the value delivered?
□ (3) No new Pass-Through methods (re-routing without value)?
□ (4) No Information Leakage (internal detail of file A appears in consumer file B)?
□ (5) New comments = explain intent/why/context (do not repeat syntax)?
□ (6) Did I add ESSENTIAL (domain) or ACCIDENTAL complexity? (If accidental → remove BEFORE commit.)
□ (7) If I changed public interface: did I update / write contract docstring first?
□ (8) Consistency: does this code follow the same names / patterns / error handling as the rest of the module?
```

### D.5 MAP: When to use which principle (8 canonical situations)

| Situation | Key principles | Che integration |
|---|---|---|
| Creating NEW class / module from scratch | D.2 #2 (deep), #3 (abstraction), #6 (general-purpose), #13 (comments first) | che-spec §6 hints + Before-You-Code (D.3) |
| Refactoring existing module that is "bad" | D.2 #1 (enemy complexity), #4 (not shallow), #9 (together), #10 (errors out) | che-code-review HIGH findings → auto-fix |
| Creating public interface / tRPC API / REST | D.2 #5 (no leakage), #8 (pull down), #12 (restriction, not choice), #15 (consistency) | scope-checker CHECK4 env + design doc |
| Error handling / edge cases | D.2 #10 (define errors out of existence) + §2 security | code-review MEDIUM findings |
| Naming functions / parameters / variables | D.1 RF10 (not obscure) + D.2 #15 (consistency) | code-review nit auto-fix |
| Writing comments / docs | D.1 RF08, RF09 (not repeating code / not internal doc) + D.2 #12, #13 (comments first) | code-review comments guideline §16 |
| Large architectural decision (new layer, new lib) | D.2 #11 (design twice) + §1 No Accidental Complexity | ADR skill (adr-architecture) mandatory |
| Planning large feature / epic (before SPEC) | D.2 #1 (complexity is enemy #1) + #7 (different abstraction per layer) | che-onboarding + xray architecture |
