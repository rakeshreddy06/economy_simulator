from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .sim.controllers import RuleBasedAIController
from .sim.engine import (
    advance_one_turn,
    apply_cross_country_effects,
    compute_real_gdp_proxy,
    default_countries,
)
from .sim.models import (
    AdvanceTurnRequest,
    AdvanceTurnResponse,
    ControllerType,
    CreateGameRequest,
    CreateGameResponse,
    GameState,
    GetGameResponse,
    PolicyAction,
    ResolveTurnRequest,
    ResolveTurnResponse,
    TurnReport,
)
from .store import InMemoryStore

app = FastAPI(title="Economy Supremacy API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

store = InMemoryStore()
rule_based_ai_controller = RuleBasedAIController()


def _country_index(state: GameState, country_name: str) -> int | None:
    return next(
        (idx for idx, country in enumerate(state.countries) if country.name == country_name),
        None,
    )


def _resolve_full_turn(
    state: GameState,
    human_country_name: str,
    human_action: PolicyAction,
) -> tuple[GameState, list[TurnReport]]:
    human_country_index = _country_index(state, human_country_name)
    if human_country_index is None:
        raise HTTPException(status_code=400, detail="human country not found in game")

    human_country = state.countries[human_country_index]
    if human_country.controller_type != ControllerType.HUMAN:
        raise HTTPException(
            status_code=400,
            detail="human_country_name must point to a country with controller_type='human'",
        )

    snapshot_countries = list(state.countries)
    actions_by_country: dict[str, PolicyAction] = {}
    for country in snapshot_countries:
        if country.name == human_country_name:
            actions_by_country[country.name] = human_action
        elif country.controller_type == ControllerType.RULE_BASED_AI:
            actions_by_country[country.name] = rule_based_ai_controller.decide_action(
                country, snapshot_countries
            )
        elif country.controller_type == ControllerType.LLM_AI:
            actions_by_country[country.name] = rule_based_ai_controller.decide_action(
                country, snapshot_countries
            )
        else:
            raise HTTPException(
                status_code=400,
                detail=f"unsupported controller type '{country.controller_type}' for country '{country.name}'",
            )

    pre_turn_by_name = {country.name: country for country in snapshot_countries}
    base_reports_by_name = {}
    updated_countries = []
    for country in snapshot_countries:
        action = actions_by_country[country.name]
        updated_country, report = advance_one_turn(country, action)
        updated_countries.append(updated_country)
        base_reports_by_name[country.name] = report

    interacted_countries = apply_cross_country_effects(updated_countries)
    final_reports = []
    for country in interacted_countries:
        before = pre_turn_by_name[country.name]
        base_report = base_reports_by_name[country.name]
        before_gdp = compute_real_gdp_proxy(before)
        after_gdp = compute_real_gdp_proxy(country)
        gdp_growth = 0.0 if before_gdp <= 0 else (after_gdp - before_gdp) / before_gdp
        final_reports.append(
            base_report.model_copy(
                update={
                    "gdp_growth": gdp_growth,
                    "unemployment_delta": country.unemployment_rate - before.unemployment_rate,
                    "inflation_delta": country.inflation_rate - before.inflation_rate,
                    "stability_delta": country.stability - before.stability,
                    "real_gdp": after_gdp,
                    "exports": country.exports,
                    "imports": country.imports,
                }
            )
        )

    updated_state = state.model_copy(update={"countries": interacted_countries})
    return updated_state, final_reports


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/games", response_model=CreateGameResponse)
def create_game(req: CreateGameRequest) -> CreateGameResponse:
    state = GameState(
        countries=default_countries(
            ai_country_count=req.ai_country_count,
            human_country_name=req.name,
        )
    )
    game_id = store.create_game(state)
    return CreateGameResponse(game_id=game_id, state=state)


@app.get("/api/games/{game_id}", response_model=GetGameResponse)
def get_game(game_id: str) -> GetGameResponse:
    try:
        state = store.get_game(game_id)
    except KeyError as e:
        raise HTTPException(status_code=404, detail="game not found") from e
    return GetGameResponse(game_id=game_id, state=state)


@app.post("/api/games/{game_id}/turn", response_model=AdvanceTurnResponse)
def advance_turn(game_id: str, req: AdvanceTurnRequest) -> AdvanceTurnResponse:
    try:
        state = store.get_game(game_id)
    except KeyError as e:
        raise HTTPException(status_code=404, detail="game not found") from e

    updated_state, reports = _resolve_full_turn(state, req.country_name, req.action)
    store.put_game(game_id, updated_state)
    report = next((item for item in reports if item.country_name == req.country_name), None)
    if report is None:
        raise HTTPException(status_code=500, detail="failed to compute human-country report")
    return AdvanceTurnResponse(game_id=game_id, state=updated_state, report=report)


@app.post("/api/games/{game_id}/turn/resolve", response_model=ResolveTurnResponse)
def resolve_turn(game_id: str, req: ResolveTurnRequest) -> ResolveTurnResponse:
    try:
        state = store.get_game(game_id)
    except KeyError as e:
        raise HTTPException(status_code=404, detail="game not found") from e

    updated_state, reports = _resolve_full_turn(state, req.human_country_name, req.human_action)
    store.put_game(game_id, updated_state)
    return ResolveTurnResponse(game_id=game_id, state=updated_state, reports=reports)
