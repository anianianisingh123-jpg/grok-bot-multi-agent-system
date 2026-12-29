# Project AI Native — Pixel-Art Short-Form Pipeline

**Role:** Nightly production pipeline for a pixel-art short-form video series.

This desk demonstrates how an agent can run a repeatable creative pipeline overnight using a simple, auditable folder state machine instead of ad-hoc prompting.

---

## Inputs

- Episode specifications placed in a `1-specs` queue folder.
- A structured protocol file defining visual constraints, asset caps, and quality checks.
- Reviewer status files written into a `3-feedback` folder.

## Outputs

- Rendered vertical short-form video packages (video file, cover image, caption, and pinned comment) moved through four explicit folders:
  1. `1-specs/` — queued episode specs
  2. `2-review/` — freshly built packages waiting for review
  3. `3-feedback/` — structured status directives (`APPROVED`, `FIX`, or `ASK`)
  4. `4-approved/` — verified final packages ready for manual upload

## Cadence

- **Nightly build run:** Processes the next queued spec in `1-specs/`, enforces daily asset caps, and verifies every file in the output package. Stays quiet when the queue is empty.
- **Follow-up feedback checks:** Runs three scheduled passes after the build to process `APPROVED` or `FIX` directives automatically.

## Guardrails

- **Manual publishing only:** The desk never posts to social platforms. Approved packages wait in `4-approved/` for me to post manually.
- **Bounded spend and noise:** Enforces a strict daily image-generation cap and stays silent unless an approval, blocker, or missing feedback requires attention.
