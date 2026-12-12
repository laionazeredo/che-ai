# Reuse Inventory — MODE B in an existing design system

MODE B was written for greenfield work: STAGE B2 creates a token collection and STAGE B3 creates components. Most product teams already have a design system: a token source (CSS variables, Tailwind config, DTCG JSON, Figma/OpenPencil variables) and a component library. In that case the main design decision on every screen is **what to reuse, what to extend and what is truly new**. This reference makes that decision an explicit, reviewable part of SPEC GATE-1.

## When it is mandatory

The inventory is **mandatory** at MODE B SPEC GATE-1 when any of these exist in the bound project:

- a token source (e.g. `tokens.css`, `tailwind.config.*`, `tokens.json`, a variable collection in the design file);
- a component library (e.g. `src/components/**`, a design-file page of components, a styleguide).

When neither exists, write `Reuse inventory: n/a (greenfield)` and use the existing token-creation and component-creation stages from the approved spec. If only one source exists, require the inventory, record the missing source, and preserve the source that does exist. Classify sources at the start of the approved run and retain that baseline on resume. A collection created by this run does not turn the approved greenfield plan into an existing-system run.

## Template

Add this section to the MODE B spec before approval:

```markdown
## Reuse inventory
Token source: <path or design collection>   ·   Component source: <path / design page or none>
Editor / required capabilities: <read, write, import/bind, or inspect as needed>
Token origin at start: <existing design variables / code-only / none>

| Row ID | Kind | Need | Existing candidate (code · design) | Decision | Justification | Tokens | Searched |
|---|---|---|---|---|---|---|---|
| C-1 | component | <what the screen needs> | <path · stable design ID, or —> | reuse / extend: <prop or variant> / new | <one line> | <tokens it binds to> | <sources, search terms and result for this row> |
```

Optional column `Source role` names the input that motivated the row: `behavior` (rules, flows, data — not visual), `visual-baseline` (layout to keep) or `exploration` (reference only). A source marked `behavior` must not dictate the visual solution; visual choices come from the approved design system. When approved copy is supplied, link its source and carry it verbatim across breakpoints; adjust the layout rather than rewriting it. Flag missing or conflicting copy in the spec.

## Rules

1. **Search before deciding.** Each `new` row needs its own non-empty `Searched` entry (source, query and result) and a justification saying why no existing piece fits.
2. **Prefer extend over new.** If an existing component, modal or screen does the job with a prop, variant or read-only mode, the decision is `extend`. Never build a parallel screen or modal for a job an existing one already does.
3. **Whole screens count.** Inventory screens and modals too, not only atoms. A detail view for a second persona is usually an `extend: readOnly` of the first persona's view.
4. **Route tokens by origin.** B2 handles only `token` rows; B3 handles only `component` rows. With existing design variables, B2 is bind-only. A missing token must have its own approved row before extending the canonical source. With a code-only source, do not bind to nonexistent design variables: use a supported, explicitly approved import/sync, record the code-to-design mapping, and keep code canonical. If unavailable, report the missing capability and stop; do not create a substitute palette. If no token source existed at the approved baseline, create or resume the first specified collection. A component library alone does not impose bind-only.
5. **Components match the inventory.** STAGE B3 creates only for `component` + `new`, and adds props/variants only for `component` + `extend`. Anything else → stop. Amend and reapprove the spec before any further write that depends on the amendment. Verify at a narrow and a wide breakpoint: record the actual component or variant, confirm its instances, text styles, token bindings and layout, and flag any detached or unverified element. A matching screenshot alone is not evidence of reuse.

6. **Preflight before editor writes.** Name the selected editor and verify the capabilities required by the approved changes, including inspection of the authoritative library and recording stable IDs. A read-only editor may support discovery but cannot execute a write-required plan. If a capability is missing, leave the editor untouched and report the exact blocker. Do not silently change backends or create parallel assets.
7. **Reconcile before retrying.** Keep the row ID, action, expected canonical destination, and approval revision in the run record. Before a write or retry, search the canonical source for the candidate or intended outcome. If the approved change already exists and matches, record the actual stable ID and verify it without repeating the write. If there are conflicting or ambiguous matches, stop rather than guess. After each write, read the result back and record its stable ID before marking the row done.
8. **Bind approval to a revision.** Use the existing approved-spec artifact and record the exact revision or digest. A material change to a source, decision, token/component write, or scope invalidates the prior approval for further writes. Present the change and obtain approval for the amended revision before resuming.

## Example (fictional)

Fictional equipment-booking app: the member dashboard extends the administrator's design system. All four rows below are component rows; the last row records its own search.

| Row ID | Kind | Need | Existing candidate (code · design) | Decision | Justification | Tokens | Searched |
|---|---|---|---|---|---|---|---|
| C-2 | component | List of upcoming bookings | `ActionCard` · "Action Card" | reuse | already covers title, meta line and one action | — | — |
| C-3 | component | Booking detail for the member | `ReservationDetailsModal` · "Modal / Reservation details" | extend: `readOnly` | same content, management actions hidden | — | — |
| C-4 | component | Monthly calendar | `BookingCalendar` · "Booking Calendar" | extend: `readOnly` | same grid; no drag, no empty-slot actions | — | — |
| C-5 | component | Collapsible profile section | — | new | no existing component groups and collapses the content | `color/border/default`, `spacing/inset/*` | design library: `accordion`, `collapsible`; code exports: `Disclosure`; no match |

Revisor check at B3: the design file has exactly one new component ("Collapsible Section") and two new variants (`readOnly`), matching the table.

## Second example (fictional)

A public information site reuses a card grid on desktop and mobile.

| Row ID | Kind | Need | Existing candidate (code · design) | Decision | Justification | Tokens | Searched |
|---|---|---|---|---|---|---|---|
| D-6 | component | Resource card on both breakpoints | `ResourceCard` · “Card / Resource” | reuse | same master, wide grid and narrow stack | `color/surface/default`, `space/card-gap` | — |
| D-7 | component | Optional artwork slot | `ContentSection` · “Section / Split” | extend: `graphic=off/on` | same section copy and ordering with or without artwork | `space/section-gap` | — |

Revisor check at B3: inspect one card on both breakpoints and the section in both states. The card stays linked to the same main component and keeps the approved copy. Turning artwork off removes its allocated space. If the narrow card is detached or the text is unstyled, record B3 as unverified rather than calling it done.
