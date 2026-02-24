---
name: tech-design-updater
description: Keep an append-only technical decision log for the Economy Supremacy / economy simulator project. Use when making or changing any technical design choice (architecture, data model, sim ordering, coefficients/config, persistence, testing, folder layout) so Codex updates `technical_design.md` with the decision, rationale, and implications.
---

# Tech Design Updater

## What to do every time
1. Identify the technical design choice being made (what is changing).
2. Capture the rationale (why), alternatives considered, and tradeoffs.
3. Update `technical_design.md`:
   - Update the relevant section(s) to reflect the new design.
   - Append a new entry to **Design Log** with today’s date (YYYY-MM-DD).

## Decision entry template (copy/paste)
Use this structure inside `technical_design.md` under **Design Log**:

- Decision:
- Context:
- Options considered:
  - Option A:
  - Option B:
- Chosen option:
- Rationale:
- Implications:
  - Code changes:
  - Config changes:
  - Testing changes:
  - Migration/persistence:

## Quality bar
- Keep entries short but specific (enough for “why did we do this?” six months later).
- Prefer concrete file paths and identifiers over vague descriptions.
- If tuning constants change, note expected gameplay effect (growth/inflation/unemployment/stability) and add/adjust tests.

