import "server-only";

const API_URL = process.env.API_URL ?? "http://localhost:8000/api";

export type MatchStatus = "scheduled" | "finished" | "cancelled";

export type Team = { id: number; name: string };

export type Odds = { home: number | null; draw: number | null; away: number | null };

export type GoalLine = {
  line: number;
  p_over: number;
  p_under: number;
  odds_over: number | null;
  odds_under: number | null;
};

export type Prediction = {
  model_version: string;
  created_at: string;
  p_home: number;
  p_draw: number;
  p_away: number;
  odds: Odds;
  home_xg: number | null;
  away_xg: number | null;
  total_xg: number | null;
  goal_lines: GoalLine[];
};

export type Match = {
  id: number;
  season: string;
  round: number | null;
  kickoff_at: string | null;
  status: MatchStatus;
  home_team: Team;
  away_team: Team;
  home_goals: number | null;
  away_goals: number | null;
  prediction: Prediction | null;
};

export type ModelVersion = {
  version: string;
  model_name: string;
  trained_at: string;
  n_matches: number;
  metrics: Partial<Record<"rps" | "log_loss" | "brier" | "accuracy" | "n_train" | "n_test", number>>;
};

export type Standing = {
  position: number;
  team: Team;
  played: number;
  wins: number;
  draws: number;
  losses: number;
  goals_for: number;
  goals_against: number;
  goal_difference: number;
  points: number;
};

export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string,
  ) {
    super(message);
  }
}

async function request<T>(path: string, params?: Record<string, string | number | undefined>) {
  const url = new URL(`${API_URL}${path}`);
  for (const [key, value] of Object.entries(params ?? {})) {
    if (value !== undefined) url.searchParams.set(key, String(value));
  }

  let response: Response;
  try {
    response = await fetch(url);
  } catch {
    throw new ApiError(503, `Brak połączenia z API (${API_URL}). Czy backend jest uruchomiony?`);
  }
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new ApiError(response.status, body?.detail ?? `Błąd API: ${response.status}`);
  }
  return (await response.json()) as T;
}

async function orNull<T>(promise: Promise<T>): Promise<T | null> {
  try {
    return await promise;
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) return null;
    throw error;
  }
}

export function getMatches(params: {
  status?: MatchStatus;
  season?: string;
  team_id?: number;
  limit?: number;
}) {
  return request<Match[]>("/matches", params);
}

export function getMatch(id: number) {
  return orNull(request<Match>(`/matches/${id}`));
}

export function getModel() {
  return orNull(request<ModelVersion>("/model"));
}

export function getSeasons() {
  return request<string[]>("/seasons");
}

export function getStandings(season: string) {
  return orNull(request<Standing[]>(`/seasons/${season}/standings`));
}
