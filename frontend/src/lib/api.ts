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
  betting_open: boolean;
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

export type User = {
  id: number;
  username: string;
  email: string;
  created_at: string;
  balance: number;
};

export type TransactionKind =
  | "signup_bonus"
  | "bet_stake"
  | "bet_payout"
  | "bet_refund"
  | "adjustment";

export type WalletTransaction = {
  id: number;
  amount: number;
  kind: TransactionKind;
  reference: string;
  created_at: string;
  balance_after: number;
};

export type Wallet = { balance: number; transactions: WalletTransaction[] };

export type BetMarket = "1x2" | "total_goals";
export type BetSelection = "home" | "draw" | "away" | "over" | "under";
export type BetStatus = "open" | "won" | "lost" | "refunded";

export type BetLeg = {
  id: number;
  match: Omit<Match, "prediction" | "betting_open">;
  market: BetMarket;
  selection: BetSelection;
  line: number | null;
  odds: number;
  status: BetStatus;
};

export type Bet = {
  id: number;
  kind: "single" | "acca";
  odds: number;
  stake: number;
  potential_payout: number;
  status: BetStatus;
  payout: number | null;
  placed_at: string;
  settled_at: string | null;
  legs: BetLeg[];
};

export type PlayerStats = {
  /** null – gracz nie postawił jeszcze żadnego kuponu */
  position: number | null;
  username: string;
  is_bot: boolean;
  bets_open: number;
  bets_settled: number;
  bets_won: number;
  bets_lost: number;
  bets_refunded: number;
  staked: number;
  returned: number;
  profit: number;
  roi: number | null;
  hit_rate: number | null;
  biggest_win: number | null;
  best_odds_won: number | null;
};

export type PlayerProfile = {
  stats: PlayerStats;
  member_since: string;
  recent_bets: Bet[];
};

export type LegRequest = {
  match_id: number;
  market: BetMarket;
  selection: BetSelection;
  line: number | null;
  odds: number;
};

export type CouponRequest = { stake: number; legs: LegRequest[] };

export type OddsChange = LegRequest;

export type Token = { access_token: string; token_type: "bearer"; expires_in: number };

export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string,
    /** Pełne `detail` z odpowiedzi, gdy backend zwraca coś więcej niż tekst. */
    readonly detail?: unknown,
  ) {
    super(message);
  }
}

type RequestOptions = {
  params?: Record<string, string | number | undefined>;
  token?: string;
  body?: unknown;
};

async function request<T>(path: string, { params, token, body }: RequestOptions = {}) {
  const url = new URL(`${API_URL}${path}`);
  for (const [key, value] of Object.entries(params ?? {})) {
    if (value !== undefined) url.searchParams.set(key, String(value));
  }

  const headers: Record<string, string> = {};
  if (token) headers.Authorization = `Bearer ${token}`;
  if (body !== undefined) headers["Content-Type"] = "application/json";

  let response: Response;
  try {
    response = await fetch(url, {
      method: body === undefined ? "GET" : "POST",
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(503, `Brak połączenia z API (${API_URL}). Czy backend jest uruchomiony?`);
  }
  if (!response.ok) {
    const data = await response.json().catch(() => null);
    const detail = data?.detail;
    const message =
      typeof detail === "string"
        ? detail
        : typeof detail?.message === "string"
          ? detail.message
          : `Błąd API: ${response.status}`;
    throw new ApiError(response.status, message, detail);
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
  return request<Match[]>("/matches", { params });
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

export function login(body: { login: string; password: string }) {
  return request<Token>("/auth/login", { body });
}

export function register(body: { username: string; email: string; password: string }) {
  return request<Token>("/auth/register", { body });
}

/** Wygasła lub sfałszowana sesja to po prostu brak użytkownika, a nie błąd strony. */
async function orAnonymous<T>(token: string | undefined, fetcher: (token: string) => Promise<T>) {
  if (!token) return null;
  try {
    return await fetcher(token);
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) return null;
    throw error;
  }
}

export function getMe(token: string | undefined) {
  return orAnonymous(token, (t) => request<User>("/me", { token: t }));
}

export function getWallet(token: string | undefined) {
  return orAnonymous(token, (t) => request<Wallet>("/me/wallet", { token: t }));
}

export function getMyBets(token: string | undefined, settled?: boolean) {
  return orAnonymous(token, (t) =>
    request<Bet[]>("/me/bets", { token: t, params: { settled: settled?.toString(), limit: 100 } }),
  );
}

export function getMyStats(token: string | undefined) {
  return orAnonymous(token, (t) => request<PlayerStats>("/me/stats", { token: t }));
}

export function getLeaderboard() {
  return request<PlayerStats[]>("/leaderboard");
}

export function getPlayer(username: string) {
  return orNull(request<PlayerProfile>(`/players/${encodeURIComponent(username)}`));
}

export function placeBets(token: string, coupons: CouponRequest[]) {
  return request<{ bets: Bet[]; balance: number }>("/bets", { token, body: { coupons } });
}
