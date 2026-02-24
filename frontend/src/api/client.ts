import type {
  AdvanceTurnResponse,
  CreateGameRequest,
  CreateGameResponse,
  GetGameResponse,
  PolicyAction,
  ResolveTurnResponse,
} from "./types";

const API_BASE =
  import.meta.env.VITE_API_BASE?.toString() ?? "http://localhost:8000";

async function http<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
  });

  if (!res.ok) {
    const text = await res.text();
    throw new Error(`${res.status} ${res.statusText}: ${text}`);
  }
  return (await res.json()) as T;
}

export async function createGame(
  name: string,
  aiCountryCount: number,
): Promise<CreateGameResponse> {
  const payload: CreateGameRequest = {
    name,
    ai_country_count: aiCountryCount,
  };
  return await http<CreateGameResponse>("/api/games", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function getGame(gameId: string): Promise<GetGameResponse> {
  return await http<GetGameResponse>(`/api/games/${gameId}`);
}

export async function advanceTurn(
  gameId: string,
  countryName: string,
  action: PolicyAction,
): Promise<AdvanceTurnResponse> {
  return await http<AdvanceTurnResponse>(`/api/games/${gameId}/turn`, {
    method: "POST",
    body: JSON.stringify({ country_name: countryName, action }),
  });
}

export async function resolveTurn(
  gameId: string,
  humanCountryName: string,
  humanAction: PolicyAction,
): Promise<ResolveTurnResponse> {
  return await http<ResolveTurnResponse>(`/api/games/${gameId}/turn/resolve`, {
    method: "POST",
    body: JSON.stringify({
      human_country_name: humanCountryName,
      human_action: humanAction,
    }),
  });
}
