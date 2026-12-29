# Verification, Critic Gates & Weekly Harness Stress Tests

Unchecked agent loops compound small errors fast: a misread table row turns into a bad macro thesis, or a broken routine quietly stops running for two weeks. This system uses **three distinct verification layers** so failures surface early.

---

## 1. Per-Output Isolated Critic Gates

Recurring research deliverables (like the Daily Macro Note and Weekly Macro Brief) pass through dedicated critic checks before they are considered finished. Critic passes run in separate sessions from the writer and are capped (up to two passes for daily notes) so runs stay bounded.

| Critic Check | What It Catches | Example Defect |
|---|---|---|
| **Fact & Math Critic** | Wrong arithmetic, inverted signs, mismatched dates, or claims that contradict the underlying raw JSON. | Annualizing a fiscal figure over the wrong number of months. |
| **Must-Cover Check** | Major scheduled prints, central-bank decisions, or sovereign auctions omitted from the day's note. | Missing a regional Fed survey or same-day Treasury note auction. |
| **Style & Consistency Critic** | Unexpanded abbreviations, inline citation clutter, or a takeaway that settles a contested cause without evidence. | Leaving `TGA` or `FHFA` unexpanded in a table body while expanding other acronyms. |
| **Publish-Check Gate** | Leftover internal status tags (e.g., `pending critic PASS`), positioning language, or missing captions. | Blocking delivery if a draft still carries an internal review banner. |

---

## 2. Independent Red Team Audits

For long-form hypothesis testing in Project Clean Slate, self-review is not enough. [Red Team](../agents/red-team.md) sits outside Clean Slate's hierarchy and reports directly to me:

- **Confirmation-Bias Audit:** Checks whether *Evidence Against* received equal rigor and sourcing as *Evidence For*, and whether every load-bearing claim is tagged **Fact**, **Inference**, or **Opinion**.
- **Data-Vintage & Provenance Check:** Re-pulls primary releases directly to test whether a memo relied on a superseded data vintage. In the real [December 28, 2026 Steelman Pass](../samples/red-team-steelman-pass-2026-12-28.md), Red Team caught a Federal Reserve Distributional Financial Accounts revision that lowered the Top 1% wealth share from 32.5% to 29.0%—materially weakening one of my own thesis claims.

---

## 3. Weekly Harness Stress Test

Every Sunday evening, a read-only system audit checks the health of the multi-agent harness itself:

1. **Routine Health:** Confirms scheduled routines actually ran on cadence and flags silent failures or expired sessions.
2. **Connector Status:** Verifies active data and workspace connectors are healthy.
3. **Repo vs. Workspace Drift:** Checks whether the documented system matches live desk folders and skills.
4. **Standing-Rule Spot-Check:** Samples recent outputs against formatting, provenance, and approval rules.
5. **Per-Desk Fact Check:** Spot-checks at least one factual claim per active desk against its primary source.
6. **Usage & Budget Review:** Flags runaway runs or unnecessary compute spend.

**Output contract:** Maximum **one page**—a compact `PASS / WARN / FAIL` scorecard with at most three proposed fixes. The stress test is strictly **read-only**: it reports findings and never mutates routines, files, or configurations without my approval.
