export function fmtPct(x: number): string {
  return `${(x * 100).toFixed(1)}%`;
}

export function fmtInt(x: number): string {
  return Math.round(x).toLocaleString();
}

export function fmtMoney(x: number): string {
  const abs = Math.abs(x);
  const sign = x < 0 ? "-" : "";
  if (abs >= 1e12) return `${sign}${(abs / 1e12).toFixed(2)}T`;
  if (abs >= 1e9) return `${sign}${(abs / 1e9).toFixed(2)}B`;
  if (abs >= 1e6) return `${sign}${(abs / 1e6).toFixed(2)}M`;
  return `${sign}${abs.toFixed(0)}`;
}

