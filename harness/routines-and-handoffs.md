# Routines & Inter-Agent Handoffs

Most multi-agent demos break down in two places: agents either spam the user when nothing happened, or pass vague chat summaries between each other until the original numbers distort. This harness addresses both with **quiet-by-default routines** and **artifact-based handoffs**.

---

## Scheduled Routines & Quiet Rules

Recurring work runs on fixed schedules, and event-style routines have a **quiet rule** so they stay silent when there is nothing new:

| Desk | Recurring Routine | Cadence | Quiet / Guardrail Rule |
|---|---|---|---|
| **Bridgewater** | Daily Macro Note | Weekday mornings | Runs primary-source scan, deterministic calc script, and isolated critic passes before filing. |
| **Bridgewater** | Weekly Macro Brief | Friday afternoons | Synthesizes week-long indicator changes; zero positioning calls. |
| **Pershing Square** | Company Deep Dive & Weekly Monitor | Weekday mornings + Sunday evenings | Uses deterministic DCF engine for valuation math; read-only account boundary. |
| **Clean Slate** | Weekly Working Run | Weekly | Updates Hypothesis Register, open evidence packs, scenario checks, and Scorecard. |
| **Red Team** | Verdict Audit & Steelman Pass | Per memo + Weekly | Runs independently; reports directly to me without Chief or Clean Slate filtering. |
| **Social Media** | Weekday Post Draft | Weekday mornings | Stays silent if other desks have no fresh, defensible insight; draft-only. |
| **Project AI Native** | Nightly Build & Feedback Checks | Nightly | Stays silent if `1-specs/` is empty; stops at `4-approved/` for manual upload. |
| **Frontier Files** | Script Batch, Mute Check, 48h Scorecard | Weekly + Daily | Stays silent on 48h updates when no post has newly matured; leaves missing platform metrics blank rather than zero. |

---

## Artifact-Based Handoffs

Desks rarely hand off raw chat transcripts. Instead, they exchange structured files stored in shared workspaces:

- **Research → Program Desk:** Bridgewater and Pershing Square file completed hypothesis verdict memos and provenance logs for Clean Slate's Hypothesis Register.
- **Program Desk → Red Team:** Completed verdict memos trigger an independent Red Team audit that checks primary sources, data vintages, and equal weight for counter-evidence.
- **Research Desks → Social Media:** The LinkedIn drafting desk queries recent highlights from Chief, Bridgewater, Pershing Square, and Canvas Study to draft a single post for review.
- **Queue → Build → Feedback:** The pixel-art video pipeline hands off state strictly through four folders (`1-specs/`, `2-review/`, `3-feedback/`, `4-approved/`) with explicit first-line status directives (`APPROVED`, `FIX`, `ASK`).

---

## End-to-End Walkthrough: A Weekday Morning Macro Note

Here is the exact lifecycle of a single scheduled run—the **Daily Macro Note** (see the real [December 29, 2026 output](../samples/macro-daily-note-2026-12-29.md)):

1. **Trigger:** The weekday morning routine wakes the Bridgewater desk and loads the [Macro Daily Note skill](skills/macro-daily-note.md).
2. **Primary Data Pull (Offloaded Script):** A scripted scan fetches raw files directly from primary publishers (Federal Reserve H.4.1, NY Fed SOFR/IORB/ON RRP, TreasuryDirect auction results, ECB, Bundesbank, Dallas Fed, and FRED release calendars) into a dated `raw/` folder with a fetch log.
3. **Deterministic Math:** A Python calculation script computes basis-point moves, 5-session z-scores, reserve/TGA weekly changes, and auction bid-to-cover deltas into structured JSON—no mental arithmetic by the LLM.
4. **Drafting:** The desk drafts the 350–420 word note following the hard-data-in-table, mechanism-in-prose contract and appends primary sources at the bottom.
5. **Isolated Critic Gate (Max 2 Passes):** Independent review passes check four failure modes:
   - *Fact/Math:* Do table numbers and directional claims match the raw JSON and primary files?
   - *Must-Cover:* Did any major overnight central-bank release or Treasury auction get missed?
   - *Style/Consistency:* Are abbreviations expanded, prose free of inline citation clutter, and mechanisms internally consistent?
   - *Publish-Check:* Zero positioning language and no leftover internal placeholders.
6. **Delivery:** Once critic checks clear, the note is rendered and filed for my morning review—and any relevant regime insight becomes available as input to downstream desks (Clean Slate or Social Media).
