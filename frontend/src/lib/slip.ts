import { useSyncExternalStore } from "react";

import type { BetMarket, BetSelection, OddsChange } from "@/lib/api";

export type SlipPick = {
  key: string;
  matchId: number;
  matchLabel: string;
  market: BetMarket;
  selection: BetSelection;
  line: number | null;
  /** Kurs nieprzycięty, dokładnie taki jak z API – backend porównuje go z bieżącym. */
  odds: number;
  label: string;
  marketLabel: string;
};

export type SlipMode = "single" | "acca";

type SlipState = { picks: SlipPick[]; mode: SlipMode };

const STORAGE_KEY = "okregowka_slip";
const EMPTY: SlipState = { picks: [], mode: "acca" };

export const MAX_PICKS = 10;

export function pickKey(
  matchId: number,
  market: BetMarket,
  selection: BetSelection,
  line: number | null,
) {
  return `${matchId}:${market}:${selection}:${line ?? ""}`;
}

let state: SlipState | null = null;
const listeners = new Set<() => void>();

function load(): SlipState {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    return raw ? { ...EMPTY, ...JSON.parse(raw) } : EMPTY;
  } catch {
    return EMPTY;
  }
}

function getSnapshot(): SlipState {
  state ??= load();
  return state;
}

function setState(next: SlipState) {
  state = next;
  window.localStorage.setItem(STORAGE_KEY, JSON.stringify(next));
  listeners.forEach((listener) => listener());
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  const onStorage = (e: StorageEvent) => {
    if (e.key === STORAGE_KEY) {
      state = load();
      listener();
    }
  };
  window.addEventListener("storage", onStorage);
  return () => {
    listeners.delete(listener);
    window.removeEventListener("storage", onStorage);
  };
}

export function useBetSlip(): SlipState {
  return useSyncExternalStore(subscribe, getSnapshot, () => EMPTY);
}

/** Klik w kurs: dodaje typ, a drugi klik go usuwa. Nowy typ z tego samego meczu zastępuje stary. */
export function togglePick(pick: SlipPick) {
  const current = getSnapshot();
  if (current.picks.some((p) => p.key === pick.key)) {
    removePick(pick.key);
    return;
  }
  const others = current.picks.filter((p) => p.matchId !== pick.matchId);
  if (others.length >= MAX_PICKS) return;
  setState({ ...current, picks: [...others, pick] });
}

export function removePick(key: string) {
  const current = getSnapshot();
  setState({ ...current, picks: current.picks.filter((p) => p.key !== key) });
}

export function clearPicks() {
  setState({ ...getSnapshot(), picks: [] });
}

export function setMode(mode: SlipMode) {
  setState({ ...getSnapshot(), mode });
}

export function applyOddsChanges(changes: OddsChange[]) {
  const updated = new Map(
    changes.map((c) => [pickKey(c.match_id, c.market, c.selection, c.line), c.odds]),
  );
  const current = getSnapshot();
  setState({
    ...current,
    picks: current.picks.map((p) => (updated.has(p.key) ? { ...p, odds: updated.get(p.key)! } : p)),
  });
}

export function roundedOdds(odds: number) {
  return Number(odds.toFixed(2));
}

export function accumulatorOdds(picks: SlipPick[]) {
  return roundedOdds(picks.reduce((total, p) => total * roundedOdds(p.odds), 1));
}

/** Kwota z pola tekstowego („12,5” albo „12.50”) w groszach; null, gdy niepoprawna. */
export function parseCents(text: string): number | null {
  const match = /^\s*(\d+)(?:[.,](\d{0,2}))?\s*$/.exec(text);
  if (!match) return null;
  return Number(match[1]) * 100 + Number((match[2] ?? "").padEnd(2, "0"));
}

/** Wygrana w groszach: stawka × kurs obcięta w dół – tak samo jak na serwerze. */
export function payoutCents(stakeCents: number, odds: number) {
  return Math.floor((stakeCents * Math.round(odds * 100)) / 100);
}