# PUBLISHABLE SPEC COMMENT TEMPLATE

> Used by `che-ship` right after the DRAFT PR is created (single PR §A-4.5, stack §B-4.5).
> **What it is:** a *publishable* rendering of the Approved SPEC, posted as one PR comment. The PR body
> tells a reviewer what the diff does; this comment tells a reader which **parameters** the delivery was
> built on — so a human or another agent can challenge the premises *before* trusting the code.
> **Language:** ENGLISH by default (only another language if the user explicitly asks).
> **Size budget:** ≤60 lines. Trim the raw SPEC; never dump the file.
> **Hard rules:** repository paths and URLs only — **never a path from the operator's machine**; never a
> secret, token, PII or raw email; no internal decision-log ids or reviewer names.

---

## 🧭 Publishable SPEC — <slug>

**Ask (what this delivers):** <one sentence, plain language — the outcome, not the implementation.>

### 📐 Premises (taken as given)

<!-- Bullets only. What the design assumed about the environment, data, contracts and behaviour.
     If a premise is uncertain, mark it "(assumed)" so a reader knows to challenge it. -->

- <upstream contract / data shape assumed — e.g. "Stripe sends `charge.refunded` exactly once per refund id.">
- <environment / config assumed — e.g. "Postgres ≥ 15; RLS (Row-Level Security) enabled on every new table.">
- <scope boundary assumed — e.g. "(assumed) partial refunds are out of scope for this iteration.">

### 📏 Business rules (enforced by the code)

<!-- One bullet per rule, plain language, no code. A tester should be able to read these and write a case. -->

- <rule — e.g. "An order can be refunded at most once; a second attempt is rejected, not queued.">
- <rule — e.g. "Only the organisation that owns the booking can see or refund it.">

### 🎯 Decisions (chosen, with the reason)

<!-- The options weighed and the one taken. This is the part reviewers most need: WHY this, why not the alternative. -->

| Decision | Chosen | Rejected alternative | Why |
| --- | --- | --- | --- |
| <topic> | <what we did> | <what we did not> | <one-line reason> |

### ✅ Acceptance criteria (traceable)

<!-- The AC ids from the SPEC, one line each, so a reader can map each AC to a slice/commit in the diff. -->

- **AC-1** — <criterion in plain language>
- **AC-2** — <criterion in plain language>

### ⏭️ Deferred / open questions

<!-- Anything intentionally out of scope in this delivery, with the SPEC §1 deferred list. "none" if empty. -->

- <deferred item — and the reason it is not in this PR>

---

<!-- ⬇️ FILLED EXAMPLE — keep visible so agents copy the style, then replace with real content. ⬇️ -->
<!-- The same refund feature used across the che reference templates. -->

## 🧭 Publishable SPEC — refund-order

**Ask (what this delivers):** let an event organiser return a customer's money for a paid order, safely and only once.

### 📐 Premises (taken as given)

- Stripe delivers `charge.refunded` exactly once per refund, but the platform's own API response may arrive after the webhook.
- Postgres ≥ 15; every new table ships with RLS (Row-Level Security — Postgres per-row access rules).
- (assumed) Partial refunds are out of scope for this iteration — refunds are all-or-nothing.

### 📏 Business rules (enforced by the code)

- An order can be refunded at most once; a second attempt is rejected, never queued.
- Only the organisation that owns the booking can trigger or see a refund.
- A refund is only offered while the order is paid and the event is still refundable.

### 🎯 Decisions (chosen, with the reason)

| Decision | Chosen | Rejected alternative | Why |
| --- | --- | --- | --- |
| Idempotency | DB lock + Stripe key (120 s) | Trust the webhook alone | The webhook can beat the API response; a lock makes the outcome deterministic. |
| Partial refunds | Not supported | Support any amount | Product wants all-or-nothing this iteration; a partial path doubles the states to test. |

### ✅ Acceptance criteria (traceable)

- **AC-1** — A paid, refundable order refunds successfully and shows "Completed".
- **AC-2** — A duplicate Stripe webhook does not double-refund nor flip a completed refund back to "Processing".
- **AC-3** — An organisation cannot see or refund another organisation's order.

### ⏭️ Deferred / open questions

- Partial refunds — deferred to a later iteration (see SPEC §1 deferred list).
