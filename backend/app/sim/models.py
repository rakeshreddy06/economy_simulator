from __future__ import annotations

from enum import StrEnum
from typing import Optional

from pydantic import BaseModel, Field

# Keep model_copy available when running on Pydantic v1 (e.g. distro packages).
if not hasattr(BaseModel, "model_copy"):
    def _model_copy(self, *, update=None, deep: bool = False):
        return self.copy(update=update, deep=deep)

    BaseModel.model_copy = _model_copy  # type: ignore[attr-defined]


class InvestmentFocus(StrEnum):
    INFRASTRUCTURE = "infrastructure"
    EDUCATION = "education"
    HEALTHCARE = "healthcare"


class ControllerType(StrEnum):
    HUMAN = "human"
    RULE_BASED_AI = "rule_based_ai"
    LLM_AI = "llm_ai"


class PolicyAction(BaseModel):
    tax_rate: float = Field(ge=0.0, le=0.60)
    gov_spending: float = Field(ge=0.0)
    policy_interest_rate: float = Field(ge=0.0, le=0.25)
    investment_focus: Optional[InvestmentFocus] = None


class CountryState(BaseModel):
    name: str
    controller_type: ControllerType
    area: float = Field(gt=0.0)
    turn: int = 0

    population: float = Field(gt=0.0)
    workforce_rate: float = Field(ge=0.30, le=0.80)

    productivity: float = Field(gt=0.0)
    unemployment_rate: float = Field(ge=0.0, le=0.30)

    inflation_rate: float = Field(ge=-0.02, le=0.25)
    policy_interest_rate: float = Field(ge=0.0, le=0.25)

    tax_rate: float = Field(ge=0.0, le=0.60)
    gov_spending: float = Field(ge=0.0)
    debt: float = Field(ge=0.0)

    exports: float = Field(ge=0.0, default=0.0)
    imports: float = Field(ge=0.0, default=0.0)

    stability: float = Field(ge=0.0, le=100.0)


class TurnReport(BaseModel):
    country_name: str
    gdp_growth: float
    unemployment_delta: float
    inflation_delta: float
    stability_delta: float
    deficit: float
    debt: float
    real_gdp: float
    exports: float
    imports: float


class GameState(BaseModel):
    countries: list[CountryState]


class CreateGameRequest(BaseModel):
    name: str = "Playerland"
    ai_country_count: int = Field(default=5, ge=2, le=5)


class CreateGameResponse(BaseModel):
    game_id: str
    state: GameState


class GetGameResponse(BaseModel):
    game_id: str
    state: GameState


class AdvanceTurnRequest(BaseModel):
    country_name: str
    action: PolicyAction


class AdvanceTurnResponse(BaseModel):
    game_id: str
    state: GameState
    report: TurnReport


class ResolveTurnRequest(BaseModel):
    human_country_name: str
    human_action: PolicyAction


class ResolveTurnResponse(BaseModel):
    game_id: str
    state: GameState
    reports: list[TurnReport]
