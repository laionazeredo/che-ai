# Shared Engineering Che — Cursor Adapter

This Cursor environment uses the shared Trae/Codex/Claude/Cursor Engineering Che.

## Canonical engineering rules

The authoritative engineering rulebook is:

$CHE_HOME/skills/engineering-contracts/SKILL.md

Do not duplicate engineering rules in this file.

## Agent output contract (managerial by default)

Every Cursor response and every generated document is **decision-first**, summarised and visual-first — never a raw operational dump. For status, phase boundaries and completion, emit the **Digest**: status (one line) · decision needed (or `none`) · ≤3 key changes · a table or Mermaid once ≥3 items are compared or sequenced · confidence · next step. One decision at a time, no option menu beyond two choices, no walls of prose. Full rules: `engineering-contracts` §18 + §23.

## Canonical Che workflow

Feature/refactor workflow:

1. che-architect
2. che-onboarding
3. che-spec
4. che-plan
5. che-act
6. che-developer
7. che-qa
8. che-compliance
9. che-scope-checker
10. che-ship

Bug workflow uses che-fix.

## Runtime

The Che runtime is resolved through the `che` CLI (`che compute_paths`, `che ensure_dirs`).

Cursor sessions use SESSION_ID (compatible with Trae).

## Worktree safety

One Che session is bound to one worktree.

Generated Che artifacts must use the canonical session contract and must never be written inside the user's source worktree.

## Rules & Skills

Prefer Che skills from the shared skills directory.

In Cursor, skills are mapped to `.cursor/rules/*.mdc`.
Slash commands are available via the Agent interface.
