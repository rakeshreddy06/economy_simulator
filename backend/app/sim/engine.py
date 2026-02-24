from __future__ import annotations

from dataclasses import dataclass
from statistics import fmean

from .models import ControllerType, CountryState, InvestmentFocus, PolicyAction, TurnReport


@dataclass(frozen=True)
class Tunables:
    potential_growth: float = 0.02
    neutral_rate: float = 0.03

    inflation_a: float = 0.60
    inflation_b: float = 0.40

    unemployment_c: float = 0.50

    stability_base: float = 0.80
    stability_u: float = 40.0
    stability_pi: float = 25.0
    stability_debt: float = 8.0

    export_k: float = 0.12
    import_k: float = 0.14

    pop_growth: float = 0.008


def _clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


def _real_gdp(state: CountryState) -> float:
    workforce = state.population * state.workforce_rate
    employed = workforce * (1.0 - state.unemployment_rate)
    return employed * state.productivity


def compute_real_gdp_proxy(state: CountryState) -> float:
    return _real_gdp(state)


def _debt_ratio(debt: float, gdp: float) -> float:
    if gdp <= 0:
        return 10.0
    return debt / gdp


def _apply_investment_effects(state: CountryState, focus: InvestmentFocus | None) -> CountryState:
    if focus is None:
        return state

    if focus == InvestmentFocus.INFRASTRUCTURE:
        return state.model_copy(update={"productivity": state.productivity * 1.010})
    if focus == InvestmentFocus.EDUCATION:
        return state.model_copy(update={"productivity": state.productivity * 1.006})
    if focus == InvestmentFocus.HEALTHCARE:
        return state.model_copy(update={"stability": _clamp(state.stability + 0.6, 0.0, 100.0)})

    return state


def _competitiveness(state: CountryState) -> float:
    return (state.productivity / 100.0) + (state.stability / 100.0)


def apply_cross_country_effects(countries: list[CountryState]) -> list[CountryState]:
    if len(countries) <= 1:
        return countries

    adjusted: list[CountryState] = []
    for country in countries:
        peers = [peer for peer in countries if peer.name != country.name]
        if not peers:
            adjusted.append(country)
            continue

        peer_avg_inflation = fmean(peer.inflation_rate for peer in peers)
        peer_avg_unemployment = fmean(peer.unemployment_rate for peer in peers)
        peer_avg_stability = fmean(peer.stability for peer in peers)
        peer_avg_competitiveness = fmean(_competitiveness(peer) for peer in peers)

        own_competitiveness = _competitiveness(country)
        comp_gap = own_competitiveness - peer_avg_competitiveness

        # Coupling pass: countries influence each other via prices, labor stress, confidence, and trade pressure.
        inflation = _clamp(
            country.inflation_rate + 0.15 * (peer_avg_inflation - country.inflation_rate),
            -0.02,
            0.25,
        )
        unemployment = _clamp(
            country.unemployment_rate
            + 0.10 * (peer_avg_unemployment - country.unemployment_rate)
            - 0.03 * comp_gap,
            0.0,
            0.30,
        )
        stability = _clamp(
            country.stability + 0.10 * (peer_avg_stability - country.stability),
            0.0,
            100.0,
        )

        export_scale = _clamp(1.0 + 0.12 * comp_gap, 0.85, 1.15)
        import_scale = _clamp(1.0 - 0.08 * comp_gap, 0.85, 1.15)
        exports = max(0.0, country.exports * export_scale)
        imports = max(0.0, country.imports * import_scale)

        adjusted.append(
            country.model_copy(
                update={
                    "inflation_rate": inflation,
                    "unemployment_rate": unemployment,
                    "stability": stability,
                    "exports": exports,
                    "imports": imports,
                }
            )
        )

    return adjusted


def advance_one_turn(
    state: CountryState,
    action: PolicyAction,
    tunables: Tunables = Tunables(),
) -> tuple[CountryState, TurnReport]:
    last_gdp = _real_gdp(state)

    next_state = state.model_copy(
        update={
            "tax_rate": action.tax_rate,
            "gov_spending": action.gov_spending,
            "policy_interest_rate": action.policy_interest_rate,
        }
    )
    next_state = _apply_investment_effects(next_state, action.investment_focus)

    gdp = _real_gdp(next_state)
    gdp_growth = 0.0 if last_gdp <= 0 else (gdp - last_gdp) / last_gdp

    inflation_next = next_state.inflation_rate + (
        tunables.inflation_a * (gdp_growth - tunables.potential_growth)
        - tunables.inflation_b * (next_state.policy_interest_rate - tunables.neutral_rate)
    )
    inflation_next = _clamp(inflation_next, -0.02, 0.25)

    unemployment_next = next_state.unemployment_rate + tunables.unemployment_c * (
        tunables.potential_growth - gdp_growth
    )
    unemployment_next = _clamp(unemployment_next, 0.0, 0.30)

    revenue = next_state.tax_rate * gdp
    deficit = next_state.gov_spending - revenue
    debt_interest = next_state.debt * next_state.policy_interest_rate
    debt_next = max(0.0, next_state.debt + deficit + debt_interest)

    debt_ratio = _debt_ratio(debt_next, gdp)
    stability_next = next_state.stability + (
        tunables.stability_base
        - tunables.stability_u * unemployment_next
        - tunables.stability_pi * inflation_next
        - tunables.stability_debt * debt_ratio
    )
    stability_next = _clamp(stability_next, 0.0, 100.0)

    competitiveness = (next_state.productivity / 100.0) + (stability_next / 100.0)
    exports_next = max(0.0, tunables.export_k * gdp * competitiveness)
    imports_next = max(0.0, tunables.import_k * gdp * (1.05 - next_state.tax_rate))

    population_next = max(1.0, next_state.population * (1.0 + tunables.pop_growth))

    updated = next_state.model_copy(
        update={
            "turn": next_state.turn + 1,
            "inflation_rate": inflation_next,
            "unemployment_rate": unemployment_next,
            "debt": debt_next,
            "exports": exports_next,
            "imports": imports_next,
            "stability": stability_next,
            "population": population_next,
        }
    )

    report = TurnReport(
        country_name=state.name,
        gdp_growth=gdp_growth,
        unemployment_delta=unemployment_next - state.unemployment_rate,
        inflation_delta=inflation_next - state.inflation_rate,
        stability_delta=stability_next - state.stability,
        deficit=deficit,
        debt=debt_next,
        real_gdp=gdp,
        exports=exports_next,
        imports=imports_next,
    )
    return updated, report


def _human_country_seed(name: str) -> CountryState:
    return CountryState(
        name=name,
        controller_type=ControllerType.HUMAN,
        area=420_000,
        turn=0,
        population=14_000_000,
        workforce_rate=0.57,
        productivity=50.0,
        unemployment_rate=0.09,
        inflation_rate=0.035,
        policy_interest_rate=0.032,
        tax_rate=0.20,
        gov_spending=360_000_000,
        debt=2_900_000_000,
        exports=0.0,
        imports=0.0,
        stability=66.0,
    )


def _ai_country_seeds() -> list[CountryState]:
    return [
        CountryState(
            name="Borealis",
            controller_type=ControllerType.RULE_BASED_AI,
            area=1_100_000,
            turn=0,
            population=21_000_000,
            workforce_rate=0.56,
            productivity=58.0,
            unemployment_rate=0.075,
            inflation_rate=0.028,
            policy_interest_rate=0.031,
            tax_rate=0.23,
            gov_spending=520_000_000,
            debt=4_500_000_000,
            exports=0.0,
            imports=0.0,
            stability=72.0,
        ),
        CountryState(
            name="Cyrenia",
            controller_type=ControllerType.RULE_BASED_AI,
            area=2_450_000,
            turn=0,
            population=39_000_000,
            workforce_rate=0.54,
            productivity=53.0,
            unemployment_rate=0.10,
            inflation_rate=0.040,
            policy_interest_rate=0.034,
            tax_rate=0.21,
            gov_spending=780_000_000,
            debt=7_800_000_000,
            exports=0.0,
            imports=0.0,
            stability=63.0,
        ),
        CountryState(
            name="Deltora",
            controller_type=ControllerType.RULE_BASED_AI,
            area=760_000,
            turn=0,
            population=18_000_000,
            workforce_rate=0.58,
            productivity=61.0,
            unemployment_rate=0.065,
            inflation_rate=0.024,
            policy_interest_rate=0.030,
            tax_rate=0.24,
            gov_spending=490_000_000,
            debt=3_700_000_000,
            exports=0.0,
            imports=0.0,
            stability=75.0,
        ),
        CountryState(
            name="Estavia",
            controller_type=ControllerType.RULE_BASED_AI,
            area=3_200_000,
            turn=0,
            population=52_000_000,
            workforce_rate=0.52,
            productivity=49.0,
            unemployment_rate=0.11,
            inflation_rate=0.045,
            policy_interest_rate=0.036,
            tax_rate=0.19,
            gov_spending=930_000_000,
            debt=9_900_000_000,
            exports=0.0,
            imports=0.0,
            stability=59.0,
        ),
        CountryState(
            name="Faron",
            controller_type=ControllerType.RULE_BASED_AI,
            area=610_000,
            turn=0,
            population=16_000_000,
            workforce_rate=0.55,
            productivity=56.0,
            unemployment_rate=0.082,
            inflation_rate=0.031,
            policy_interest_rate=0.032,
            tax_rate=0.22,
            gov_spending=410_000_000,
            debt=3_400_000_000,
            exports=0.0,
            imports=0.0,
            stability=69.0,
        ),
    ]


def default_countries(ai_country_count: int = 5, human_country_name: str = "Playerland") -> list[CountryState]:
    bounded_ai_count = max(2, min(5, ai_country_count))
    ai_countries = _ai_country_seeds()[:bounded_ai_count]

    resolved_human_name = (human_country_name or "").strip() or "Playerland"
    if resolved_human_name in {country.name for country in ai_countries}:
        resolved_human_name = f"{resolved_human_name} (Human)"

    return [_human_country_seed(resolved_human_name), *ai_countries]
