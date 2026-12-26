---
name: "che-product-ux"
description: "Define product journeys, information architecture, interaction states, and acceptance examples from approved sources. Use before designing a product feature or revising an existing flow, not for social creatives or visual production."
---

# Che Product UX

Turn an agreed product problem into an implementable interaction contract. Work
with Che's product and UX playbooks, not in place of them. Use the existing
Che context and spec workflow when context or approval is missing.

## Inputs and authority

- Confirm the audience, job to be done, current flow, scope, and constraints.
- Use approved research and requirements for behaviour, the current product
  reference for observed behaviour, and the approved copy source for literal
  wording. Cite the source and revision; do not treat a mockup as a business rule.
- When sources conflict, show the conflict and its impact. Do not invent policy,
  permissions, or approved copy. Mark proposals explicitly.

## Workflow

1. Map the entry point, decisions, key actions, and a clear exit. Start with the
   happy path; add only the alternate paths and states the feature needs.
2. Define the information and actions for each screen or section. Include
   relevant permissions, empty/loading/error states, recovery, keyboard flow,
   and what changes on narrow screens. Use quiet, informative feedback.
3. Link copy by element. Carry approved text verbatim and identify drafts or
   missing copy. Explain distinctions that might otherwise change a user's decision.
4. Write acceptance examples with observable results and evidence. Include at
   least one realistic exception when it changes the path. Record assumptions and
   decisions separately and get approval through the existing Che spec process
   before handing off unresolved material decisions.

## Output and handoff

Use the approved Che spec as the record; do not create a competing spec or a
second decision log. Hand off source links and revisions, journey, section/state
map, copy provenance, acceptance examples, and unresolved decisions to
[che-product-ui](../che-product-ui/SKILL.md). UX owns structure and behaviour;
do not edit components, tokens, or a design file as part of this skill.

**Fictional example:** A booking-change flow confirms the old and new times.
If the new slot is no longer available, keep the old booking, explain the
outcome and return focus to the slot picker. This is an acceptance example,
not a UI layout.
