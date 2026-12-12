---
name: "che-product-ui"
description: "Assemble and review product interfaces using an approved UX contract, visual baseline, and design system. Use for product screen craft, responsive variants, and library reuse, not for social creatives."
---

# Che Product UI

Assemble the right interface from the right components. Keep the approved
experience intact and reuse the design system from the start.

## Before assembly

- Start with the approved [product UX handoff](../che-product-ux/SKILL.md) or an
  equivalent approved spec. Check the reference for appearance, the spec and
  copy source for structure and text, and the project's designated library
  for reusable components, styles, and tokens. Record conflicts instead of
  choosing silently.
- Confirm the target file, approved scope, and editor capabilities before any
  write. Follow Che's existing design backend contract for the selected editor.
  If the editor is read-only or cannot inspect or bind what the plan needs,
  report the blocker and stop at an inventory. Do not substitute raw values
  or claim a component was linked from a screenshot alone.
- Map each section and meaningful state to a component and variant. Record the
  candidate path or design ID, required bindings, and one decision: **reuse**,
  **extend**, or **new**. Prefer extension when it preserves behaviour. For a new
  component, show where you searched and why reuse or extension does not fit.
  Keep this inventory in the approved spec or handoff, not a parallel tracker.

## Assemble and review

1. Reuse the canonical instance where it fits. For a gap, approve the extension
   or create a reusable team component in the designated staging library
   **before** placing instances. Do not detach a master, leave loose shapes or
   unstyled text for later, or promote to the core library without approval.
2. Assemble with the project's semantic tokens, text styles, and layout
   primitives (Auto Layout or equivalent). Preserve approved copy literally
   and adapt the layout to it. Record missing tokens or states and resolve them
   with the responsible owner; do not create a parallel palette or library.
3. Inspect the assembled result at a narrow and wide breakpoint, including a
   long label and any significant exception state. Check the actual instance
   IDs and bindings, alignment, reflow, focus, contrast and touch targets.
   Report what was not verifiable separately from what passed.

## Output and boundaries

Deliver the screen and library links, the section-to-component mapping, and the
QA evidence with remaining issues. Use the existing Che delivery and review
workflow. This skill does not redefine the journey, rewrite approved copy, or
change how `che-social-ui-designer` handles campaigns and social creatives.

**Fictional example:** For a booking-change screen, reuse the existing time
picker and add the approved unavailable state to it if needed. Keep the
original booking summary and verify focus returns to the picker on both
layouts. Do not build a second picker for the same job.
