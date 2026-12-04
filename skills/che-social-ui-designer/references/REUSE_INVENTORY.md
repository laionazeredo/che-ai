# Reuse Inventory — MODE B in an existing design system

MODE B was written for greenfield work: STAGE B2 creates a token collection and STAGE B3 creates components. Most product teams already have a design system: a token source (CSS variables, Tailwind config, DTCG JSON, Figma/OpenPencil variables) and a component library. In that case the main design decision on every screen is **what to reuse, what to extend and what is truly new**. This reference makes that decision an explicit, reviewable part of SPEC GATE-1.

## When it is mandatory

The inventory is **mandatory** at MODE B SPEC GATE-1 when any of these exist in the bound project:

- a token source (e.g. `tokens.css`, `tailwind.config.*`, `tokens.json`, a variable collection in the design file);
- a component library (e.g. `src/components/**`, a design-file page of components, a styleguide).

When neither exists, write `Reuse inventory: n/a (greenfield)` and use the existing token-creation and component-creation stages from the approved spec. If only one source exists, require the inventory, record the missing source, and preserve the source that does exist.

## Template

Add this section to the MODE B spec before approval:

```markdown
## Reuse inventory
Token source: <path or design collection>   ·   Component source: <path / design page or none>
Searched: <where you looked and with which terms>

| Need | Existing candidate (code · design) | Decision | Justification | Tokens |
|---|---|---|---|---|
| <what the screen needs> | <Component · design node name, or —> | reuse / extend: <prop or variant> / new | <one line> | <tokens it binds to> |
```

Optional column `Source role` names the input that motivated the row: `behavior` (rules, flows, data — not visual), `visual-baseline` (layout to keep) or `exploration` (reference only). A source marked `behavior` must not dictate the visual solution; visual choices come from the approved design system. When approved copy is supplied, link its source and carry it verbatim across breakpoints; adjust the layout rather than rewriting it. Flag missing or conflicting copy in the spec.

## Rules

1. **Search before deciding.** Each `new` row needs a non-empty `Searched` line and a justification saying why no existing piece fits.
2. **Prefer extend over new.** If an existing component, modal or screen does the job with a prop, variant or read-only mode, the decision is `extend`. Never build a parallel screen or modal for a job an existing one already does.
3. **Whole screens count.** Inventory screens and modals too, not only atoms. A detail view for a second persona is usually an `extend: readOnly` of the first persona's view.
4. **Bind-only tokens.** With a token source present, STAGE B2 creates **no** new collection and no raw values; it only binds layers to existing tokens. A missing token is a `new` row with its own justification; stop for approval before extending the existing token source. A component library alone does not make B2 bind-only if no token source exists.
5. **Components match the inventory.** STAGE B3 runs `create_component` only for `new` rows and adds props/variants only for `extend` rows. Anything else → STOP and amend the inventory with the user. Verify at a narrow and a wide breakpoint: record the actual component or variant, confirm its instances, text styles, token bindings and layout, and flag any detached or unverified element. A matching screenshot alone is not evidence of reuse.

## Example (anonymised)

Scheduling app, second persona (staff member) gets a home screen built from the manager's design system.

| Need | Existing candidate (code · design) | Decision | Justification | Tokens |
|---|---|---|---|---|
| List of upcoming shifts | `ActionCard` · "Action Card" | reuse | already covers title, meta line and one action | — |
| Shift detail for the staff member | `AllocationDetailsModal` · "Modal / Allocation details" | extend: `readOnly` | same content, management actions hidden | — |
| Monthly calendar | `ShiftBoard` · "Shift Board" | extend: `readOnly` | same grid; no drag, no empty-slot actions | — |
| Collapsible profile section | — | new | nothing in the system shows/hides grouped content | `color/border/default`, `spacing/inset/*` |

Revisor check at B3: the design file has exactly one new component ("Collapsible Section") and two new variants (`readOnly`), matching the table.

## Second example (fictional)

A public information site reuses a card grid on desktop and mobile.

| Need | Existing candidate (code · design) | Decision | Justification | Tokens |
|---|---|---|---|---|
| Resource card on both breakpoints | `ResourceCard` · “Card / Resource” | reuse | same master, wide grid and narrow stack | `color/surface/default`, `space/card-gap` |
| Optional artwork slot | `ContentSection` · “Section / Split” | extend: `graphic=off/on` | same section copy and ordering with or without artwork | `space/section-gap` |

Revisor check at B3: inspect one card on both breakpoints and the section in both states. The card stays linked to the same main component and keeps the approved copy. Turning artwork off removes its allocated space. If the narrow card is detached or the text is unstyled, record B3 as unverified rather than calling it done.
