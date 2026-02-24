export type InvestmentFocus = "infrastructure" | "education" | "healthcare";
export type ControllerType = "human" | "rule_based_ai" | "llm_ai";

export type PolicyAction = {
  tax_rate: number;
  gov_spending: number;
  policy_interest_rate: number;
  investment_focus?: InvestmentFocus | null;
};

export type CountryState = {
  name: string;
  controller_type: ControllerType;
  area: number;
  turn: number;
  population: number;
  workforce_rate: number;
  productivity: number;
  unemployment_rate: number;
  inflation_rate: number;
  policy_interest_rate: number;
  tax_rate: number;
  gov_spending: number;
  debt: number;
  exports: number;
  imports: number;
  stability: number;
};

export type GameState = {
  countries: CountryState[];
};

export type CreateGameRequest = {
  name: string;
  ai_country_count: number;
};

export type CreateGameResponse = {
  game_id: string;
  state: GameState;
};

export type GetGameResponse = {
  game_id: string;
  state: GameState;
};

export type TurnReport = {
  country_name: string;
  gdp_growth: number;
  unemployment_delta: number;
  inflation_delta: number;
  stability_delta: number;
  deficit: number;
  debt: number;
  real_gdp: number;
  exports: number;
  imports: number;
};

export type AdvanceTurnResponse = {
  game_id: string;
  state: GameState;
  report: TurnReport;
};

export type ResolveTurnResponse = {
  game_id: string;
  state: GameState;
  reports: TurnReport[];
};
