# Skill: Macro Daily Note (Sanitized)

> *Sanitized from the live `macro-daily-note` skill used by the Macro & Debt Cycle desk. Internal paths, tool-specific flags, and workspace IDs have been removed; the workflow, data contract, and critic gates are preserved verbatim in structure.*

---

## Purpose

Produce a concise weekday morning macro brief (**350–420 words** of prose plus **one compact data table**) covering global debt-cycle plumbing, sovereign auctions, rates, currencies, and central-bank reaction functions.

---

## Layout & Voice Contract

1. **Visuals hold the data; prose explains the mechanism.** Levels, basis-point changes, auction metrics, and policy odds live in the table. Body paragraphs keep at most 1–2 headline numbers inline.
2. **No inline citations.** Source names and caveats belong in the table caption and the bottom **Sources** line, never inside body paragraphs.
3. **Plain desk voice, zero positioning.** Explain what happened, why it matters for financial conditions, and what competing explanations exist. Never recommend a trade, hedge, or portfolio allocation.
4. **Abbreviation discipline.** Spell out `SOFR`, `IORB`, `PCE`, and `ON RRP` on first use, then abbreviate. Expand other technical acronyms clearly.

---

## Required Structure

1. **Headline:** One factual claim naming the primary move or release.
2. **Lead paragraph:** Main macro development, transmission mechanism, and pointer to the table.
3. **Single Summary Table:**
   - Currencies (key pairs, 1d/5d moves, range context)
   - Sovereign auctions (size, clearing yield, bid-to-cover, indirect share vs. prior sale)
   - Bonds & credit (2y/10y/30y yields, curve slope, key foreign yields, high-yield spread)
   - Key economic release (headline, sub-indexes, revisions, historical average)
   - Funding & central-bank balance sheet (SOFR vs. IORB, ON RRP, bank reserves, TGA, standing repo usage)
   - Policy-decision probability scorecard (desk probability vs. market-implied odds)
   - Today's release & auction schedule
4. **Body blocks:** Rates & Supply, Activity & Inflation, **Plumbing**, **Scorecard**, **Watch next**, and **Sources**.

---

## Execution & Critic Gate

1. Pull primary releases (central banks, Treasury, statistical agencies, FRED) via scripted fetch into a dated `raw/` directory.
2. Compute all deltas, spreads, and standardized moves in a deterministic Python script before drafting.
3. Run isolated critic passes (maximum **2 passes** for dailies):
   - `fact-math` — verify every number, sign, and calculation against raw files.
   - `must-cover` — confirm no major scheduled print or auction was skipped.
   - `style-consistency` — check abbreviation rules, mechanism consistency, and absence of inline citation clutter.
   - `publish-check` — confirm no internal draft banners or positioning language remain.
4. If a secondary source is used (for example, market-implied rate odds via financial press), disclose the caveat explicitly in the table caption.
