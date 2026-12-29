# Template: Red-Team Verdict Audit & Steelman Pass

Used by the independent [Red Team](../agents/red-team.md) desk. Reports directly to the human owner.

---

## Part 1 — Hypothesis Verdict Memo Audit

- **Hypothesis Reviewed:** `[H1–H10: one-sentence claim]`
- **Owning Desk:** `[Clean Slate | Bridgewater | Pershing Square]`
- **Overall Gate Verdict:** `[PASS | FAIL — REVISE]`

### Gate Checklist

| Gate | Status | Notes |
|---|---|---|
| **1. Equal weight to counter-evidence** | `[PASS/FAIL]` | Was *Evidence Against* argued as rigorously as *Evidence For*, with comparable sourcing and visuals? |
| **2. Primary sources first** | `[PASS/FAIL]` | Are key figures traced to primary releases rather than secondhand commentary? |
| **3. Data provenance** | `[PASS/FAIL]` | Any silent series splices, unlabeled `ESTIMATE` values, or unflagged `UNVERIFIED` gaps? |
| **4. Fact / Inference / Opinion tags** | `[PASS/FAIL]` | Is every load-bearing claim tagged accurately without smuggling opinion as fact? |
| **5. Scenarios vs. forecasts** | `[PASS/FAIL]` | Are model outputs framed strictly as scenarios under stated assumptions? |
| **6. No positioning bleed** | `[PASS/FAIL]` | Does the memo stay clear of buy, sell, or sizing calls? |

### Blocking Defects (Must Fix Before Acceptance)

1. `[Specific defect, exact section, and what evidence or correction is required]`

### Strongest Unanswered Counter-Argument

`[2–4 sentences steelmanning the single best objection the memo failed to address.]`

---

## Part 2 — Standing Steelman Pass

Grade each standing objection using only **`SURVIVES`**, **`WOUNDED`**, or **`FATAL`**.

| # | Standing Steelman | Prior Grade | Current Grade | Key New Evidence / Rationale |
|---|---|---|---|---|
| 1 | `[Objection 1]` | `[Grade]` | `[Grade]` | `[Primary-sourced rationale]` |
| 2 | `[Objection 2]` | `[Grade]` | `[Grade]` | `[Primary-sourced rationale]` |
| ... | ... | ... | ... | ... |
