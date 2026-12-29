# Skill: Clean Slate Verdict Memo (Sanitized)

> *Sanitized from the live `clean-slate-verdict-memo` skill governing hypothesis testing across Clean Slate, Bridgewater, Pershing Square, and Red Team.*

---

## Purpose

Produce an unbiased, evidence-first written call on a single research hypothesis (`H1` through `H10`). The desk that owns the hypothesis writes the memo; [Red Team](../../agents/red-team.md) audits it independently for confirmation bias before acceptance.

---

## Required Section Order

Leave no section out and keep the headings in order:

1. **Hypothesis** — Name the hypothesis (`H1`–`H10`) and state the claim in one sentence exactly as listed in the Hypothesis Register.
2. **Bottom line** — Exactly two sentences: the first states the call; the second gives the strongest reason, including the strongest counter-evidence when the call turns on it.
3. **Verdict and confidence** — State whether the evidence supports the hypothesis, breaks it, or is not yet sufficient to decide. Explain confidence in plain words (no invented numeric confidence scale).
4. **Evidence for** — Sourced observations supporting the hypothesis. Hard figures live in tables and charts, not prose chains.
5. **Evidence against** — Observations cutting against the hypothesis, argued with the **same depth, sourcing standard, and visual support** as *Evidence for*. A token counter-section written only to be dismissed fails the gate.
6. **Fact, inference, opinion** — Tag every load-bearing claim with one of three labels:
   - **`FACT`** — A figure or event taken from a named primary source.
   - **`INFERENCE`** — A conclusion drawn from those facts, with the logical step stated.
   - **`OPINION`** — A judgment the facts do not force.
7. **What would change this** — The specific observation, print, or revision that would flip the verdict, and where it would come from.
8. **Data gaps** — Missing series, superseded vintages, every figure marked `UNVERIFIED`, and every second-source disagreement.
9. **Visuals** — One idea per chart or table, with a source caption and explicit markers for any series break or methodology change.

---

## Hard Acceptance Gates

A verdict memo fails Red Team review if it violates any of the following:

1. **Equal weight:** *Evidence against* is argued as hard as *Evidence for*.
2. **Report format:** Hard data in visuals; prose explains mechanisms; citations in captions or Sources.
3. **Primary sources first:** Official releases, statistical tables, statutes, and filings beat secondhand articles.
4. **Estimates labeled:** Constructed or interpolated figures carry an `ESTIMATE` tag and state the method.
5. **Scenarios, not forecasts:** Every deterministic model run is framed strictly as a scenario under stated assumptions.
6. **No positioning bleed:** Zero buy, sell, size, or hedge recommendations.
7. **Human approval:** Nothing leaves the workspace without explicit review.
8. **Evidence, not ghostwriting:** Memos stay in plain desk prose; long-form writing remains in my own words.
