from __future__ import annotations

from statistics import fmean
from typing import Protocol

from .models import CountryState, InvestmentFocus, PolicyAction


class CountryController(Protocol):
    def decide_action(self, country: CountryState, countries: list[CountryState]) -> PolicyAction:
        raise NotImplementedError


def _clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


def _real_gdp(country: CountryState) -> float:
    workforce = country.population * country.workforce_rate
    employed = workforce * (1.0 - country.unemployment_rate)
    return employed * country.productivity


class RuleBasedAIController:
    def decide_action(self, country: CountryState, countries: list[CountryState]) -> PolicyAction:
        tax_rate = country.tax_rate
        gov_spending = country.gov_spending
        policy_rate = country.policy_interest_rate

        peers = [peer for peer in countries if peer.name != country.name]
        peer_avg_inflation = fmean(peer.inflation_rate for peer in peers) if peers else country.inflation_rate
        peer_avg_unemployment = (
            fmean(peer.unemployment_rate for peer in peers) if peers else country.unemployment_rate
        )
        peer_avg_productivity = fmean(peer.productivity for peer in peers) if peers else country.productivity

        if country.inflation_rate > 0.06:
            policy_rate += 0.01
            gov_spending *= 0.98
        elif country.unemployment_rate > 0.10:
            policy_rate -= 0.005
            gov_spending *= 1.03

        if peer_avg_inflation > 0.05:
            policy_rate += 0.003
        if country.unemployment_rate > peer_avg_unemployment + 0.01:
            gov_spending *= 1.02

        gdp = _real_gdp(country)
        debt_ratio = (country.debt / gdp) if gdp > 0 else 10.0
        if debt_ratio > 1.20:
            tax_rate += 0.01
            gov_spending *= 0.97

        if country.productivity < peer_avg_productivity:
            focus = InvestmentFocus.INFRASTRUCTURE
        elif country.stability < 65.0:
            focus = InvestmentFocus.HEALTHCARE
        else:
            focus = InvestmentFocus.EDUCATION

        return PolicyAction(
            tax_rate=_clamp(tax_rate, 0.0, 0.60),
            gov_spending=max(0.0, gov_spending),
            policy_interest_rate=_clamp(policy_rate, 0.0, 0.25),
            investment_focus=focus,
        )
