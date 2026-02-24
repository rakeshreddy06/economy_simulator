import React, { useEffect, useMemo, useState } from "react";
import type { AdvanceTurnResponse, InvestmentFocus, PolicyAction } from "../api/types";
import { advanceTurn, createGame } from "../api/client";
import { fmtInt, fmtMoney, fmtPct } from "./format";

function clamp(n: number, lo: number, hi: number): number {
  return Math.max(lo, Math.min(hi, n));
}

export function App(): React.ReactElement {
  const [gameId, setGameId] = useState<string | null>(null);
  const [state, setState] = useState<AdvanceTurnResponse["state"] | null>(null);
  const [report, setReport] = useState<AdvanceTurnResponse["report"] | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedCountryName, setSelectedCountryName] = useState<string | null>(null);
  const [countryName, setCountryName] = useState("Playerland");
  const [aiCountryCount, setAiCountryCount] = useState(5);

  const currentCountry = useMemo(() => {
    if (!state || !selectedCountryName) return null;
    return state.countries.find((country) => country.name === selectedCountryName) ?? null;
  }, [state, selectedCountryName]);

  const [taxRate, setTaxRate] = useState(0.22);
  const [govSpending, setGovSpending] = useState(500_000_000);
  const [policyRate, setPolicyRate] = useState(0.03);
  const [focus, setFocus] = useState<InvestmentFocus | "none">("none");

  const canPlay = gameId !== null && state !== null;
  const isHumanSelected = currentCountry?.controller_type === "human";

  useEffect(() => {
    if (!currentCountry) return;
    setTaxRate(currentCountry.tax_rate);
    setGovSpending(currentCountry.gov_spending);
    setPolicyRate(currentCountry.policy_interest_rate);
    setFocus("none");
  }, [currentCountry]);

  const suggestedAction: PolicyAction | null = currentCountry
    ? {
        tax_rate: clamp(taxRate, 0, 0.6),
        gov_spending: Math.max(0, govSpending),
        policy_interest_rate: clamp(policyRate, 0, 0.25),
        investment_focus: focus === "none" ? null : focus,
      }
    : null;

  async function onCreateGame(): Promise<void> {
    setError(null);
    setBusy(true);
    try {
      const res = await createGame(countryName.trim() || "Playerland", aiCountryCount);
      setGameId(res.game_id);
      setState(res.state);
      const humanCountry = res.state.countries.find((country) => country.controller_type === "human");
      setSelectedCountryName(humanCountry?.name ?? res.state.countries[0]?.name ?? null);
      setReport(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  }

  async function onAdvanceTurn(): Promise<void> {
    if (!gameId || !suggestedAction || !currentCountry) return;
    if (!isHumanSelected) {
      setError("Select your human-controlled country to advance a turn.");
      return;
    }
    setError(null);
    setBusy(true);
    try {
      const res = await advanceTurn(gameId, currentCountry.name, suggestedAction);
      setState(res.state);
      setReport(res.report);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div style={{ fontFamily: "system-ui, Segoe UI, sans-serif", padding: 24, maxWidth: 980, margin: "0 auto" }}>
      <h1 style={{ margin: 0 }}>Economy Supremacy</h1>
      <p style={{ marginTop: 8, color: "#444" }}>
        Multi-country simulation where your turn resolves all AI countries in the same tick.
      </p>

      {!canPlay ? (
        <section style={{ display: "flex", gap: 12, alignItems: "center", marginTop: 16, flexWrap: "wrap" }}>
          <input
            value={countryName}
            onChange={(e) => setCountryName(e.target.value)}
            placeholder="Human country name"
            style={{ padding: 10, width: 220 }}
            disabled={busy}
          />
          <label style={{ display: "grid", gap: 6 }}>
            <span>AI Countries</span>
            <select
              value={aiCountryCount}
              onChange={(e) => setAiCountryCount(Number(e.target.value))}
              style={{ padding: 8 }}
              disabled={busy}
            >
              <option value={2}>2</option>
              <option value={3}>3</option>
              <option value={4}>4</option>
              <option value={5}>5</option>
            </select>
          </label>
          <button onClick={onCreateGame} disabled={busy} style={{ padding: "10px 14px" }}>
            {busy ? "Creating..." : "Create Game"}
          </button>
        </section>
      ) : (
        <>
          <section style={{ marginTop: 16 }}>
            <h2 style={{ marginTop: 0 }}>Countries</h2>
            <div
              style={{
                display: "grid",
                gridTemplateColumns: "repeat(auto-fit, minmax(230px, 1fr))",
                gap: 12,
              }}
            >
              {state?.countries.map((country) => {
                const selected = country.name === selectedCountryName;
                return (
                  <button
                    key={country.name}
                    onClick={() => setSelectedCountryName(country.name)}
                    disabled={busy}
                    style={{
                      textAlign: "left",
                      border: selected ? "2px solid #0058cc" : "1px solid #ddd",
                      borderRadius: 10,
                      padding: 12,
                      background: selected ? "#f0f7ff" : "#fff",
                      cursor: "pointer",
                    }}
                  >
                    <div style={{ fontWeight: 700, marginBottom: 6 }}>{country.name}</div>
                    <div>Area: {fmtInt(country.area)} km2</div>
                    <div>Controller: {country.controller_type}</div>
                    <div>Turn: {country.turn}</div>
                    <div>Population: {fmtInt(country.population)}</div>
                    <div>Stability: {country.stability.toFixed(1)} / 100</div>
                  </button>
                );
              })}
            </div>
          </section>

          <section
            style={{
              display: "grid",
              gridTemplateColumns: "1fr 1fr",
              gap: 16,
              marginTop: 16,
              alignItems: "start",
            }}
          >
            <div style={{ border: "1px solid #ddd", borderRadius: 10, padding: 16 }}>
              <h2 style={{ marginTop: 0 }}>Selected Country</h2>
              {currentCountry && (
                <dl style={{ display: "grid", gridTemplateColumns: "180px 1fr", rowGap: 8, margin: 0 }}>
                  <dt>Name</dt>
                  <dd style={{ margin: 0 }}>{currentCountry.name}</dd>
                  <dt>Area</dt>
                  <dd style={{ margin: 0 }}>{fmtInt(currentCountry.area)} km2</dd>
                  <dt>Controller</dt>
                  <dd style={{ margin: 0 }}>{currentCountry.controller_type}</dd>
                  <dt>Turn</dt>
                  <dd style={{ margin: 0 }}>{currentCountry.turn}</dd>
                  <dt>Population</dt>
                  <dd style={{ margin: 0 }}>{fmtInt(currentCountry.population)}</dd>
                  <dt>Productivity</dt>
                  <dd style={{ margin: 0 }}>{currentCountry.productivity.toFixed(2)}</dd>
                  <dt>Unemployment</dt>
                  <dd style={{ margin: 0 }}>{fmtPct(currentCountry.unemployment_rate)}</dd>
                  <dt>Inflation</dt>
                  <dd style={{ margin: 0 }}>{fmtPct(currentCountry.inflation_rate)}</dd>
                  <dt>Policy rate</dt>
                  <dd style={{ margin: 0 }}>{fmtPct(currentCountry.policy_interest_rate)}</dd>
                  <dt>Tax rate</dt>
                  <dd style={{ margin: 0 }}>{fmtPct(currentCountry.tax_rate)}</dd>
                  <dt>Gov spending</dt>
                  <dd style={{ margin: 0 }}>{fmtMoney(currentCountry.gov_spending)}</dd>
                  <dt>Debt</dt>
                  <dd style={{ margin: 0 }}>{fmtMoney(currentCountry.debt)}</dd>
                  <dt>Stability</dt>
                  <dd style={{ margin: 0 }}>{currentCountry.stability.toFixed(1)} / 100</dd>
                  <dt>Exports</dt>
                  <dd style={{ margin: 0 }}>{fmtMoney(currentCountry.exports)}</dd>
                  <dt>Imports</dt>
                  <dd style={{ margin: 0 }}>{fmtMoney(currentCountry.imports)}</dd>
                </dl>
              )}
            </div>

            <div style={{ border: "1px solid #ddd", borderRadius: 10, padding: 16 }}>
              <h2 style={{ marginTop: 0 }}>Policy (This Turn)</h2>
              {!isHumanSelected && (
                <p style={{ marginTop: 0, color: "#8a5a00" }}>
                  Policy controls apply only to your human-controlled country.
                </p>
              )}
              <div style={{ display: "grid", gap: 12 }}>
                <label style={{ display: "grid", gap: 6 }}>
                  <span>Tax rate ({fmtPct(taxRate)})</span>
                  <input
                    type="range"
                    min={0}
                    max={0.6}
                    step={0.005}
                    value={taxRate}
                    onChange={(e) => setTaxRate(Number(e.target.value))}
                    disabled={busy || !isHumanSelected}
                  />
                </label>

                <label style={{ display: "grid", gap: 6 }}>
                  <span>Government spending ({fmtMoney(govSpending)})</span>
                  <input
                    type="number"
                    value={govSpending}
                    onChange={(e) => setGovSpending(Number(e.target.value))}
                    disabled={busy || !isHumanSelected}
                    style={{ padding: 8 }}
                  />
                </label>

                <label style={{ display: "grid", gap: 6 }}>
                  <span>Policy interest rate ({fmtPct(policyRate)})</span>
                  <input
                    type="range"
                    min={0}
                    max={0.25}
                    step={0.0025}
                    value={policyRate}
                    onChange={(e) => setPolicyRate(Number(e.target.value))}
                    disabled={busy || !isHumanSelected}
                  />
                </label>

                <label style={{ display: "grid", gap: 6 }}>
                  <span>Investment focus</span>
                  <select
                    value={focus}
                    onChange={(e) => setFocus(e.target.value as InvestmentFocus | "none")}
                    disabled={busy || !isHumanSelected}
                    style={{ padding: 8 }}
                  >
                    <option value="none">None</option>
                    <option value="infrastructure">Infrastructure</option>
                    <option value="education">Education</option>
                    <option value="healthcare">Healthcare</option>
                  </select>
                </label>

                <button onClick={onAdvanceTurn} disabled={busy || !isHumanSelected} style={{ padding: "10px 14px" }}>
                  {busy ? "Simulating..." : "Advance Turn (You + AI)"}
                </button>
              </div>
            </div>
          </section>

          <section style={{ marginTop: 16, border: "1px solid #ddd", borderRadius: 10, padding: 16 }}>
            <h2 style={{ marginTop: 0 }}>Turn Report</h2>
            {report ? (
              <dl style={{ display: "grid", gridTemplateColumns: "220px 1fr", rowGap: 8, margin: 0 }}>
                <dt>Country</dt>
                <dd style={{ margin: 0 }}>{report.country_name}</dd>
                <dt>Real GDP (proxy)</dt>
                <dd style={{ margin: 0 }}>{fmtMoney(report.real_gdp)}</dd>
                <dt>GDP growth</dt>
                <dd style={{ margin: 0 }}>{fmtPct(report.gdp_growth)}</dd>
                <dt>Unemployment change</dt>
                <dd style={{ margin: 0 }}>{fmtPct(report.unemployment_delta)}</dd>
                <dt>Inflation change</dt>
                <dd style={{ margin: 0 }}>{fmtPct(report.inflation_delta)}</dd>
                <dt>Stability change</dt>
                <dd style={{ margin: 0 }}>{report.stability_delta.toFixed(2)}</dd>
                <dt>Deficit</dt>
                <dd style={{ margin: 0 }}>{fmtMoney(report.deficit)}</dd>
                <dt>Debt</dt>
                <dd style={{ margin: 0 }}>{fmtMoney(report.debt)}</dd>
              </dl>
            ) : (
              <p style={{ margin: 0, color: "#444" }}>Advance a turn to see what changed.</p>
            )}
          </section>
        </>
      )}

      {error && (
        <p style={{ marginTop: 16, color: "#b00020", whiteSpace: "pre-wrap" }}>
          {error}
        </p>
      )}
      {gameId && (
        <p style={{ marginTop: 16, color: "#444" }}>
          Game ID: <code>{gameId}</code>
        </p>
      )}
    </div>
  );
}
