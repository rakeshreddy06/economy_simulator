# Economy Supremacy (Turn-Based Strategy) — Game Design (MVP)

## High Concept
A turn-based strategy game where players control countries competing for **economic supremacy**. Each turn, players choose policies and investments; the simulation updates growth, jobs, prices, budgets, and trade. The winner is the country with the highest **Supremacy Score** (or the first to hit a supremacy threshold) by the end of the game.

---

## Game Pillars
- **Readable macroeconomics:** simple, explainable cause → effect (no black-box numbers).
- **Meaningful tradeoffs:** every lever has a cost (inflation vs growth, debt vs services, etc.).
- **Strategic competition:** decisions affect rivals through trade, shocks, and (later) diplomacy.
- **Extensible systems:** MVP runs with a small set of variables; deeper features plug in later.

---

## Turn Structure (MVP)
**Turn length:** 1 year (easy pacing) or 1 quarter (more tactical). Start with **1 year**.

**Turn order:**
1. **Policy phase (player):** set taxes/spending/interest + choose one investment focus.
2. **Resolution phase (sim):**
   - Real economy update (employment, productivity, output)
   - Price update (inflation)
   - Government budget update (revenue, deficit, debt)
   - Trade update (exports/imports, net exports)
   - Society update (population, stability)
3. **Feedback phase (UI):** show results, drivers, and forecasts (next turn).
4. **Victory check:** update Supremacy Score; check win conditions.

---

## Core Country Model (MVP State)
Store these per country (minimum viable set):

### Population & Society
- `population`
- `workforce_rate` (share of population that can work)
- `stability` (0–100)

### Real Economy
- `productivity` (output per employed worker)
- `unemployment_rate` (0–30% clamp)
- `real_gdp`

### Prices & Money
- `inflation_rate` (e.g., clamp -2% to 25% early)
- `policy_interest_rate`

### Government
- `tax_rate` (0–60% clamp)
- `gov_spending` (as currency amount or % of GDP)
- `debt`
- Derived each turn: `revenue`, `deficit`, `debt_interest_cost`

### External Sector
- `competitiveness` (derived; see below)
- `exports`
- `imports`
- Derived: `net_exports`

---

## Simulation Rules (Simple, Explainable)
These are starter equations; tune constants later.

### Employment & Output
- `workforce = population * workforce_rate`
- `employed = workforce * (1 - unemployment_rate)`
- `real_gdp = employed * productivity`

### Growth (optional helper)
- `gdp_growth = (real_gdp - last_real_gdp) / last_real_gdp`
- `potential_growth` can be a small constant + productivity trend (later).

### Inflation (pressure model)
Inflation rises if growth exceeds potential or policy is too loose:
- `inflation_rate += a*(gdp_growth - potential_growth) - b*(policy_interest_rate - neutral_rate) + shock_inflation`

### Unemployment (Okun-style)
Unemployment rises when growth is below potential:
- `unemployment_rate += c*(potential_growth - gdp_growth) + shock_unemployment`

### Government Budget & Debt
- `revenue = tax_rate * real_gdp`
- `deficit = gov_spending - revenue`
- `debt_interest_cost = debt * policy_interest_rate`
- `debt += deficit + debt_interest_cost`

### Stability (simple drivers)
Stability falls with high unemployment, high inflation, and very high debt:
- `stability += s0 - s1*unemployment_rate - s2*inflation_rate - s3*(debt/real_gdp) + event_stability`
- Clamp `stability` to 0–100.

### Population (simple)
- `population += population * (birth_rate - death_rate) + net_migration`
- Later: tie migration to stability and GDP per capita.

### Trade (MVP, no exchange rates yet)
Define:
- `competitiveness = wP*productivity + wS*(stability/100)`

Then:
- `exports = kE * real_gdp * (competitiveness / world_avg_competitiveness)`
- `imports = kM * real_gdp * (domestic_demand_factor)`
- `net_exports = exports - imports`

Optional: let `net_exports` slightly influence next turn growth.

---

## Player Actions (MVP Levers)
Each turn, the player chooses:

1. **Tax rate** (↑ revenue, can ↓ growth and stability if too high)
2. **Government spending** (↑ stability and growth short-term, ↑ debt)
3. **Policy interest rate** (↓ inflation, can ↑ unemployment)
4. **One investment focus** (costs budget, adds persistent bonuses):
   - **Infrastructure:** +productivity (medium speed)
   - **Education:** +productivity (slow, strong long-term)
   - **Healthcare:** +stability, +population growth (ongoing cost)

---

## Supremacy Score (MVP)
Compute each turn (weights tuneable):
- `score = A*log(real_gdp) + B*log(real_gdp_per_capita) + C*stability`
  - penalties: high inflation, high unemployment, extreme debt ratio

**Win conditions (pick one for v1):**
- Highest score after `N` turns (e.g., 30–50 years), or
- First to reach a score threshold **and** maintain stability ≥ X for Y turns.

---

## Game Setup (MVP)
- 2–8 countries (AI or human).
- Each country starts with different:
  - population, productivity, stability, debt, trade orientation
- Difficulty adjusts AI aggressiveness and shock frequency.

---

## AI (MVP)
Rule-based policies:
- If inflation high → raise interest, reduce spending
- If unemployment high → increase spending or lower interest
- If debt ratio too high → raise taxes or cut spending
- Prefer investment focus based on “strategy personality”:
  - Growth-first, Stability-first, Balanced

---

## Expansion Roadmap (Add After MVP Works)
1. **Industries & resources:** energy/food/steel; supply constraints; production chains
2. **Trade policy:** tariffs, trade deals, embargoes, sanctions
3. **Currency & FX:** exchange rate, reserves, balance-of-payments crises
4. **Tech tree:** productivity breakthroughs, new sectors
5. **Diplomacy & blocs:** alliances, spheres of influence, aid
6. **Military & conflict:** deterrence, war damage, occupation economics
7. **Politics:** elections, ideology, corruption, reforms, coups
8. **Global events:** pandemics, commodity shocks, financial crises

