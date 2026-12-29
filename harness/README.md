# System Harness

A list of agents is not a system. What makes this setup hold together across weeks of recurring research, coursework, and media production is the **harness** underneath the agents: the shared layers that govern how work enters, how context persists, how deterministic code runs, and how outputs get checked before I ever see or approve them.

---

## Eight-Layer Harness Architecture

```mermaid
flowchart TB
    L1["1. Orchestration<br/>Chief routes requests; specialist desks own narrow domains"]
    L2["2. Shared Memory & Workspace<br/>Durable context layer + per-desk raw / clean / output folders"]
    L3["3. Skills<br/>Version-controlled behavioral contracts loaded on demand"]
    L4["4. Scheduled Routines<br/>Recurring runs with explicit triggers and quiet rules"]
    L5["5. Inter-Agent Handoffs<br/>Structured artifacts (memos, CSVs, folders) rather than chat forwarding"]
    L6["6. Compute & Code Execution<br/>Grok Build & coding agents run auditable Python scripts for data pulls and math"]
    L7["7. Verification<br/>Isolated critic passes, independent Red Team audits, weekly harness stress test"]
    L8["8. Human-in-the-Loop Approval<br/>Drafts and review folders stop at an explicit approval gate"]

    L1 --> L2 --> L3 --> L4 --> L5 --> L6 --> L7 --> L8
```

---

## How Each Layer Works

| Layer | What It Solves | Where It Lives in This Repo |
|---|---|---|
| **1. Orchestration** | Keeps domain rules isolated so equity, macro, study, and media tasks do not bleed into one another. | [Chief](../agents/chief.md), [README](../README.md) |
| **2. Memory & Workspace** | Prevents re-explaining goals and rules every session while separating raw inputs from cleaned outputs. | [Operating Rules](../rules/operating-rules.md), [Data Provenance](../rules/data-provenance.md) |
| **3. Skills** | Encodes exact output contracts (tables, tone, gates, sourcing) as reusable markdown playbooks. | [Macro Daily Note Skill](skills/macro-daily-note.md), [Verdict Memo Skill](skills/clean-slate-verdict-memo.md) |
| **4. Scheduled Routines** | Runs recurring morning briefs, weekly rollups, and overnight build loops without manual prompting. | [Routines & Handoffs](routines-and-handoffs.md) |
| **5. Inter-Agent Handoffs** | Passes structured files and registers between desks instead of lossy chat summaries. | [Routines & Handoffs](routines-and-handoffs.md) |
| **6. Compute & Code Execution** | Moves heavy data pulls, parsing, and valuation math out of LLM token generation into versioned, testable scripts built with Grok Build and coding agents. | [Valuation DCF Engine](../code/valuation/README.md) |
| **7. Verification** | Catches math errors, superseded data vintages, missing sources, and confirmation bias before delivery. | [Verification & Stress Tests](verification-and-stress-tests.md) |
| **8. Human Approval** | Ensures external messages, posts, and financial decisions go through my review. | [Operating Rules](../rules/operating-rules.md) |

---

## Offloading Heavy Computation to Coding Agents

LLMs are strong at framing mechanisms, reading filings, and checking arguments, but they should not do multi-step arithmetic or parse 50-page raw data tables in their head.

My harness splits **judgment** from **deterministic execution**:

1. **What gets offloaded:** Public data pulls (SEC EDGAR XBRL, FRED, Treasury auction tables, central-bank releases), CSV/JSON cleaning, deterministic DCF and debt-scenario math, and automated chart or HTML rendering.
2. **How it runs:** Using Grok Build and coding agents, deterministic logic is written as saved, auditable Python scripts with unit tests—such as the [SEC EDGAR DCF engine](../code/valuation/README.md) included in this repository—rather than one-off inline math.
3. **What never gets offloaded:** Final judgment, thesis calls, isolated critic passes, Red Team audits, and any external send or financial action stay strictly with the specialist agent and me. Agents spot-check key script outputs against primary sources before citing them.
