# Multi-Agent System on Grok Bot

Most people treat AI like a better search bar. You open a chat window, ask a question, copy the answer, and start over from scratch the next day.

I wanted something closer to an operating system: specialized agents that each own a narrow domain, share a common memory layer, run on predictable schedules, offload heavy math to auditable scripts, check each other's work, and stop at a human-approval boundary before anything leaves the system.

This repository is a cleaned-up public blueprint of the multi-agent architecture and harness I built on Grok Bot as an Economics & Finance student at the University of Iowa. Private data, personal accounts, credentials, and internal identifiers have been removed.

> **Disclaimer:** Two research desks in this system are named *Pershing Square* and *Bridgewater* as shorthand for the investing and macro frameworks that inspired them. They are independent student projects with no affiliation with Pershing Square Capital Management or Bridgewater Associates.

---

## The Harness (Start Here)

The agents are only the surface. What makes the system reliable is the **8-layer harness** underneath them—orchestration, shared memory, versioned skills, quiet-by-default routines, artifact-based handoffs, deterministic Python execution via Grok Build and coding agents, multi-pass verification, and human review:

- **Harness Overview & Compute Offloading:** [harness/README.md](harness/README.md) — 8-layer diagram and how judgment stays separate from deterministic script execution.
- **Routines & Inter-Agent Handoffs:** [harness/routines-and-handoffs.md](harness/routines-and-handoffs.md) — scheduled quiet rules, file-based handoffs, and a concrete end-to-end Daily Macro Note walkthrough.
- **Verification & Stress Tests:** [harness/verification-and-stress-tests.md](harness/verification-and-stress-tests.md) — isolated critic gates, Red Team audits, and the read-only weekly harness stress test.
- **Real Sanitized Skills:** [Macro Daily Note](harness/skills/macro-daily-note.md) · [Clean Slate Verdict Memo](harness/skills/clean-slate-verdict-memo.md)
- **Runnable Code:** [SEC EDGAR DCF Valuation Engine](code/valuation/README.md) — real Python package (`code/valuation/`) with unit tests (`python3 -m unittest valuation/tests/test_dcf.py`).

---

## Architecture

```mermaid
flowchart TB
    User(["Human Owner (Final Approval)"])

    subgraph Orchestration
        Chief["Chief<br/>Primary Router & Rollups"]
        Memory[("Shared Memory &<br/>Structured Workspace")]
    end

    subgraph Research["Research & Analysis Desks"]
        PS["Pershing Square<br/>Equity Research & DCF"]
        BW["Bridgewater<br/>Macro & Debt Cycle"]
        CS["Clean Slate<br/>Research Program"]
    end

    subgraph Independent["Independent Adversarial Check"]
        RT["Red Team<br/>Steelmen & Bias Audits"]
    end

    subgraph Operations["Study & Media Desks"]
        Study["Canvas Study<br/>Course Notes & Prep"]
        SM["Social Media<br/>LinkedIn Drafts"]
        PAN["Project AI Native<br/>Pixel-Art Pipeline"]
        FF["Frontier Files<br/>Archival-Montage Pipeline"]
    end

    User <--> Chief
    Chief <--> Memory
    Chief --> PS & BW & CS & Study & SM & PAN & FF

    PS & BW & CS <--> Memory
    PS & BW -->|"Hypothesis Evidence"| CS
    CS -->|"Verdict Memos"| RT
    RT ==>|"Direct Unfiltered Reviews"| User

    SM & PAN & FF -.->|"Drafts for Approval"| User
```

---

## Agent Roster

Each active desk owns a single scope, its own workspace folder, and a strict set of guardrails. An earlier recruiting desk is documented under archived projects.

| Desk | Focus | Core Outputs | Cadence |
|---|---|---|---|
| [Chief](agents/chief.md) | Primary coordinator & routing | Task routing, cross-desk status rollups | On demand + weekly rollup |
| [Pershing Square](agents/pershing-square.md) | Equity research (independent project) | Company deep dives, DCF scenario models, thesis trackers | Weekday mornings + weekly review |
| [Bridgewater](agents/bridgewater.md) | Global macro & debt cycles (independent project) | Daily macro notes, Friday weekly briefs, historical case memos | Weekday mornings + Fridays |
| [Clean Slate](agents/clean-slate.md) | Long-form research program | Hypothesis Register (H1–H10), evidence packs, scenario checks | Weekly working run |
| [Red Team](agents/red-team.md) | Independent adversarial review | Confirmation-bias audits, 7 standing steelman grades | Per memo + weekly pass |
| [Canvas Study](agents/canvas-study.md) | Coursework organization & study prep | Reading summaries, flashcards, practice quizzes, deadline lists | On demand |
| [Social Media](agents/social-media.md) | LinkedIn drafting | Short-form post drafts in my voice drawn from desk research | Weekday mornings (drafts only) |
| [Project AI Native](agents/project-ai-native.md) | Pixel-art short-form reel pipeline | Nightly builds moving through a 4-stage review loop | Nightly when specs are queued |
| [Frontier Files](agents/frontier-files.md) | Faceless archival-montage channel | Weekly script batches, source logs, post-publish scorecards | Weekly batches + daily checks |
| [Internship (Archived)](agents/archive-internship.md) | Past recruiting workflow | Target tracking, application checklists, prep notes | Retired |

---

## How Work Flows

1. **Routing through Chief.** Most requests enter through Chief, which delegates to the specialist desk that owns that domain. Specialists stay in their lane—macro questions do not bleed into study prep, and equity positioning never bleeds into macro regime notes.
2. **Shared memory, separate workspaces.** Every agent reads from a shared context layer so I do not repeat my goals, rules, or ongoing projects across chats. At the same time, each desk maintains its own structured folder so raw inputs, working drafts, and finished outputs stay organized.
3. **Scheduled routines & auditable compute.** Recurring research and production work runs on set schedules—weekday morning macro notes, weekly thesis reviews, Sunday script batches, and nightly build checks—with heavy data pulls and math executed by saved Python scripts rather than inline LLM guesses.
4. **Verification & adversarial review.** Daily and weekly macro notes pass through isolated critic gates. For long-form research, the desk that writes a hypothesis verdict is never the desk that grades it: Red Team operates independently and reports directly to me, checking primary sources and counter-evidence.
5. **Human-approval gate.** Emails, posts, and videos stop at a draft or approval stage. I review the work before it goes out.

---

## Rules, Templates & Real Sample Outputs

- **Operating Rules:** [rules/operating-rules.md](rules/operating-rules.md) — report formatting, approval gates, read-only boundaries, and separation of analysis from positioning.
- **Data Provenance:** [rules/data-provenance.md](rules/data-provenance.md) — how raw data stays immutable, how series breaks are marked, and how figures get cross-checked.
- **Templates:**
  - [Agent Brief Template](templates/agent-brief.md)
  - [Daily Macro Note Template](templates/daily-macro-note.md)
  - [Red-Team Review Template](templates/red-team-review.md)
- **Real Sample Outputs (Public Data Only):**
  - [Daily Macro Note (December 29, 2026)](samples/macro-daily-note-2026-12-29.md) — live weekday brief from the Macro & Debt Cycle desk.
  - [Red Team Steelman Pass 2 (December 28, 2026)](samples/red-team-steelman-pass-2026-12-28.md) — independent adversarial pass grading seven standing objections against primary Fed, Treasury, BoJ, and IMF data (including catching a live Fed DFA vintage revision).
