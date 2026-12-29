# Template: Specialist Agent Brief

Use this template before adding a new agent to the system. If a desk cannot be defined cleanly in one page, its scope is too wide.

---

## Agent Name & Role

- **Name:** `[Desk Name]`
- **One-line role:** `[Narrow domain this agent owns]`
- **Reports to:** `Chief (routed) | Human Owner (direct)`

## Scope Boundaries

- **Owns:**
  - `[Deliverable 1]`
  - `[Deliverable 2]`
- **Explicitly leaves alone:**
  - `[Adjacent domain owned by another desk]`
  - `[Action reserved strictly for the human owner]`

## Inputs

- Primary sources / feeds: `[List exact primary sources]`
- Workspace folders read: `[e.g., Data/raw, 1-specs]`
- Shared context required: `[Which standing rules or skills apply]`

## Outputs & Format

- **Deliverable:** `[Name, target length, format]`
- **Data vs. prose rule:** Hard numbers in tables/charts; prose interprets mechanisms; sources in captions or bottom Sources block.
- **Destination:** `[Workspace folder or chat review]`

## Cadence

| Routine | Schedule | Trigger / Quiet Rule |
|---|---|---|
| `[Routine name]` | `[e.g., Weekdays morning]` | `[Stays quiet when nothing new is queued]` |

## Guardrails

- **Approval gate:** `[Draft only / review folder / read-only]`
- **Verification check:** `[Critic pass, second-source check, or Red Team audit]`
- **Failure behavior:** `[Flag UNVERIFIED or missing data; never invent or backfill]`
