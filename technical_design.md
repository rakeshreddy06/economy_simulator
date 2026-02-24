# Economy Supremacy - Technical Design (MVP)

Last updated: 2026-02-24

## Purpose
`technical_design.md` is the engineering source of truth for implementation details:
- system architecture
- API contracts
- data schemas and validation
- turn engine execution order
- persistence strategy
- test strategy

`GAME_DESIGN.md` is the source of truth for player-facing goals, balance philosophy, and game-feel decisions.

## Scope Boundary
In scope for this document:
- how the system is built
- where logic lives
- what data is stored and validated
- how a turn is resolved in code

Out of scope for this document:
- feature ideation
- gameplay pacing goals
- economic realism arguments
- balance targets not yet encoded in implementation

## Technology Stack Decision
- Backend remains Python (FastAPI + Pydantic simulation stack).
- Web UI remains TypeScript (React + typed API client).

Engineering rationale:
- Python is the primary runtime for simulation and AI controller orchestration.
- TypeScript keeps frontend contracts strict against evolving backend schemas.
- Cross-language boundary is cleanly enforced through JSON API contracts.

## Implemented Repository Layout
- `backend/`
  - `app/main.py`: FastAPI app composition, routing, CORS setup.
  - `app/sim/models.py`: Pydantic schema layer for domain and API payloads.
  - `app/sim/engine.py`: deterministic turn transition function.
  - `app/store.py`: process-local in-memory state store.
- `frontend/`
  - `src/api/client.ts`: HTTP client and error handling.
  - `src/api/types.ts`: TypeScript contract mirror of backend payloads.
  - `src/ui/App.tsx`: UI shell for create-game, action input, and turn output.
- `contracts/README.md`: API contract notes.

## Backend Runtime Architecture
Request path for turn advancement:
1. `POST /api/games/{game_id}/turn` receives `AdvanceTurnRequest`.
2. `app/main.py` loads state from `InMemoryStore`.
3. backend validates selected country is human-controlled.
4. backend computes one action for each country (human payload + AI decisions from same snapshot).
5. `app/sim/engine.py:advance_one_turn` runs per country, then `apply_cross_country_effects` couples states.
6. Updated `GameState` is saved back to store.
7. `AdvanceTurnResponse` returns the human-country report.

Request path for mixed-controller global turn:
1. `POST /api/games/{game_id}/turn/resolve` receives `ResolveTurnRequest`.
2. backend validates `human_country_name` maps to a `controller_type='human'` country.
3. backend builds one action per country from a single snapshot:
   - human country: request payload action
   - AI countries: controller-generated action
4. backend applies `advance_one_turn` to each country in stable list order.
5. updated `GameState` and per-country reports are returned.

Constraints:
- `GameState` currently stores a country list (`countries: list[CountryState]`).
- `POST /api/games` seeds 1 human + configurable 2 to 5 AI countries.
- Storage is non-persistent and scoped to process lifetime.

## AI Controller Architecture
Current runtime model for configurable-country games:
- One human-controlled country.
- Two to five AI-controlled countries.

Controller abstraction:
- `CountryController` protocol: `decide_action(country) -> PolicyAction`.
- Human-controlled country: action comes from request payload.
- `RuleBasedAIController`: deterministic baseline policy logic (implemented).
- `LLMAIController`: reserved controller type; currently routed to rule-based fallback.

Controller registry:
- `CountryState.controller_type` persists controller assignment.
- Default mapping for new six-country game: first country human, remaining five AI.
- Allow backend-side reassignment for testing/debug scenarios.

## Turn Orchestration (Human + AI)
`POST /api/games/{game_id}/turn` and `POST /api/games/{game_id}/turn/resolve` resolve one global tick in deterministic country order:
1. lock current state snapshot for the turn
2. collect human action for selected country
3. compute AI actions for remaining countries from same snapshot
4. validate/clamp all actions
5. apply `advance_one_turn` per country in stable order
6. commit updated `GameState` and emit per-country reports

Determinism constraints:
- AI action generation must be reproducible in test mode.
- If non-deterministic models are introduced, store the produced action payload used for resolution.

## Planned Diplomacy Chat Subsystem
Purpose:
- support AI-to-AI and AI-to-human country communication without direct state mutation.

Message model (planned):
- `message_id`, `game_id`, `turn`
- `from_country`, `to_country` (or broadcast channel)
- `message_type` (`proposal`, `response`, `info`)
- `body` (text)
- `payload` (optional structured metadata)
- `created_at`

Processing boundary:
- chat/messages are append-only records
- only validated action proposals can influence simulation state
- free-text content never mutates macro state directly

Initial API surface (planned):
- `GET /api/games/{game_id}/messages`
- `POST /api/games/{game_id}/messages`

## API Contract (Implemented)
- `GET /api/health` -> liveness status
- `POST /api/games` -> create game (`CreateGameRequest`, `CreateGameResponse`)
- `GET /api/games/{game_id}` -> load game (`GetGameResponse`)
- `POST /api/games/{game_id}/turn` -> advance one full mixed-controller turn (human action + AI actions) and return human-country report (`AdvanceTurnRequest`, `AdvanceTurnResponse`)
- `POST /api/games/{game_id}/turn/resolve` -> resolve one full mixed-controller turn (`ResolveTurnRequest`, `ResolveTurnResponse`)

## Domain and Schema Model
### `CountryState`
Fields:
- identity/progress: `name`, `controller_type`, `area`, `turn`
- labor inputs: `population`, `workforce_rate`
- macro state: `productivity`, `unemployment_rate`, `inflation_rate`
- policy state: `policy_interest_rate`, `tax_rate`, `gov_spending`
- fiscal stock: `debt`
- external: `exports`, `imports`
- social: `stability`

Validation is enforced via Pydantic `Field` constraints (rate bounds, non-negative stocks/flows, and positive required values).

### `PolicyAction`
- `tax_rate` in `[0.0, 0.60]`
- `gov_spending >= 0.0`
- `policy_interest_rate` in `[0.0, 0.25]`
- `investment_focus` in `{infrastructure, education, healthcare}` or `null`

### `AdvanceTurnRequest`
- `country_name` (must point to human-controlled country in current `GameState`)
- `action` (`PolicyAction`)

### `ResolveTurnRequest`
- `human_country_name`
- `human_action` (`PolicyAction`)

### `TurnReport`
Computed outputs returned per step:
- identity: `country_name`
- deltas: `gdp_growth`, `unemployment_delta`, `inflation_delta`, `stability_delta`
- fiscal/output snapshots: `deficit`, `debt`, `real_gdp`, `exports`, `imports`

### `ResolveTurnResponse`
- `game_id`
- `state` (`GameState`)
- `reports` (`list[TurnReport]`)

### `GameState`
- `countries: list[CountryState]`
- country list is seeded at game creation as:
  - one human country (`CreateGameRequest.name`)
  - two to five AI countries (`CreateGameRequest.ai_country_count`)

## Turn Engine Specification (`advance_one_turn`)
Execution order is authoritative and currently implemented in a single function:
1. derive prior GDP proxy from prior state
2. apply policy fields from action
3. apply investment side effect
4. recompute GDP proxy and growth
5. update inflation (then clamp)
6. update unemployment (then clamp)
7. compute revenue/deficit/interest and update debt
8. compute debt ratio and update stability (then clamp)
9. compute competitiveness, exports, imports
10. update population
11. increment turn and emit report

Multi-country orchestration pass:
- after per-country `advance_one_turn`, backend runs `apply_cross_country_effects` to couple inflation, unemployment, stability, exports, and imports across countries in the same tick.

Implementation notes:
- Clamping is enforced both at schema boundaries and during simulation update.
- Engine currently has no RNG path; same input state/action yields same output.

## Configuration and Tunables
Current:
- Tunable coefficients are centralized in `backend/app/sim/engine.py` as `Tunables` dataclass.

Technical debt:
- Tunables are code-bound (not externally versioned config).
- No environment/profile-based parameter sets yet.

## Persistence Design
Current:
- `InMemoryStore` keyed by `game_id`.
- No disk persistence, no recovery, no migrations.

Planned technical direction:
- Introduce JSON save format with top-level `schemaVersion`.
- Add load-time migration path or explicit incompatibility errors.

## Testing Strategy
Current gap:
- no committed automated test suite.

Minimum engineering test baseline:
- unit tests for turn-engine transition invariants
- bounds tests for rate clamps and non-negative stock/flow fields
- deterministic regression fixtures for fixed input/action pairs
- API tests for 404 handling and response model shape
- multi-country orchestration tests (human+AI action merge and per-country update routing)
- chat subsystem tests (message append/read and no direct state mutation via chat)

## Design Log (append-only)
### 2026-02-22 - Start technical design log
- Decision: create `technical_design.md` and treat it as the authoritative place to record technical design choices and updates.
- Decision: add a Codex skill (`skills/tech-design-updater/`) that reminds/enforces updating `technical_design.md` whenever technical design choices are made.

### 2026-02-22 - Align technical design doc to implemented MVP baseline
- Decision: reframe this document from "intended architecture" to "implemented baseline + near-term targets".
- Context: previous sections described a target modular layout (`sim/`, `config/`, `persistence/`) that does not yet exist as separate modules; current code is concentrated in `backend/app/sim/engine.py`, `backend/app/sim/models.py`, and `backend/app/store.py`.
- Options considered:
  - Option A: keep aspirational structure and add a short "current status" note.
  - Option B: rewrite core sections to match current implementation and keep future targets explicit.
- Chosen option: Option B.
- Rationale: this reduces drift between docs and code, and improves onboarding and debugging by making the runtime truth explicit.
- Implications:
  - Code changes: none required by this doc update.
  - Config changes: none; tunables remain in `Tunables` dataclass.
  - Testing changes: documents missing test coverage as an immediate gap.
  - Migration/persistence: documents current in-memory limitation and future schema-version target.

### 2026-02-22 - Enforce strict separation of technical vs game design docs
- Decision:
  keep `technical_design.md` implementation-only and move design-intent language out of this file.
- Context:
  user requested strict separation to avoid mixing gameplay design with engineering specification.
- Options considered:
  - Option A:
    keep mixed document with softer wording.
  - Option B:
    add explicit scope boundary and rewrite sections to technical language only.
- Chosen option:
  Option B.
- Rationale:
  this lowers ambiguity for implementers and makes document ownership clear (`GAME_DESIGN.md` for player-facing design; `technical_design.md` for code-facing design).
- Implications:
  - Code changes:
    none.
  - Config changes:
    none.
  - Testing changes:
    no direct change; technical test baseline remains documented.
  - Migration/persistence:
    unchanged.

### 2026-02-24 - Move runtime state from single-country to multi-country game model
- Decision:
  represent each game as multiple countries and advance turns per selected country.
- Context:
  implementation now supports a basic UI with six countries, each with independent state and area.
- Options considered:
  - Option A:
    keep one-country `GameState` and run separate game instances per country.
  - Option B:
    store all countries in one `GameState` and include `country_name` in turn requests.
- Chosen option:
  Option B.
- Rationale:
  this aligns API shape with a shared multi-country session and simplifies UI/state management.
- Implications:
  - Code changes:
    `GameState.country` replaced with `GameState.countries`; `CountryState.area`, `AdvanceTurnRequest.country_name`, and `TurnReport.country_name` added.
  - Config changes:
    six predefined country seeds defined in `backend/app/sim/engine.py:default_countries`.
  - Testing changes:
    add coverage for country selection/update routing and unknown-country rejection.
  - Migration/persistence:
    no migration needed yet (in-memory only), but future persisted schema must encode `countries[]`.

### 2026-02-24 - Keep Python backend and extend architecture for AI-controlled countries
- Decision:
  keep backend in Python and design for one human + five AI country controllers with a chat subsystem.
- Context:
  project direction now includes AI agents playing the non-human countries and agent communication per turn.
- Options considered:
  - Option A:
    migrate backend to TypeScript for single-language stack.
  - Option B:
    keep Python backend and TypeScript web UI with contract boundary.
- Chosen option:
  Option B.
- Rationale:
  Python is a better fit for simulation/agent orchestration while TypeScript remains optimal for typed UI integration.
- Implications:
  - Code changes:
    add controller abstraction, per-country controller assignment, and full-turn resolver endpoint.
  - Config changes:
    add controller config defaults and deterministic test-mode flags.
  - Testing changes:
    add orchestration determinism tests and chat isolation tests.
  - Migration/persistence:
    persisted schema must later include controller assignments and message log records.

### 2026-02-24 - Implement controller assignment and mixed-controller full-turn resolver
- Decision:
  implement `controller_type` per country and add `/api/games/{game_id}/turn/resolve`.
- Context:
  project needed executable scaffolding for one human + five AI countries in a shared turn flow.
- Options considered:
  - Option A:
    keep only per-country `/turn` endpoint and orchestrate AI externally.
  - Option B:
    add backend resolver endpoint that computes and applies all country actions in one request.
- Chosen option:
  Option B.
- Rationale:
  centralizing orchestration in backend preserves deterministic ordering and consistent validation.
- Implications:
  - Code changes:
    added `ControllerType`, `CountryState.controller_type`, resolve request/response models, rule-based AI controller, and resolver endpoint.
  - Config changes:
    default country seed now marks first country `human` and remaining countries `rule_based_ai`.
  - Testing changes:
    add API tests for invalid human-country selection and stable per-country report count/order.
  - Migration/persistence:
    persisted save schema must include `controller_type` for each country.

### 2026-02-24 - Add configurable AI country count and make player turns resolve all countries
- Decision:
  allow `ai_country_count` in create-game (2 to 5) and resolve full mixed-controller state on each human turn.
- Context:
  requirement is that each player turn reflects simultaneous AI country updates and mutual cross-country impact.
- Options considered:
  - Option A:
    keep fixed five AI countries and require explicit `/turn/resolve`.
  - Option B:
    make game creation configurable and make `/turn` perform full-turn orchestration for human turns.
- Chosen option:
  Option B.
- Rationale:
  reduces UI friction and guarantees that player turns always include AI state transitions and interaction effects.
- Implications:
  - Code changes:
    added `CreateGameRequest.ai_country_count`; `/turn` now resolves all countries; AI decision logic now uses full snapshot; `apply_cross_country_effects` added.
  - Config changes:
    country seed selection now slices AI templates to requested count.
  - Testing changes:
    add API tests for `ai_country_count` bounds and verify all countries advance one turn per human action.
  - Migration/persistence:
    future persisted schema must store configured AI count or equivalent derived country list.
