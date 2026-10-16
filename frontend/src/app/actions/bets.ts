"use server";

import { refresh } from "next/cache";

import { ApiError, placeBets, type CouponRequest, type OddsChange } from "@/lib/api";
import { getToken } from "@/lib/session";

export type PlaceBetsResult =
  | { ok: true; count: number; balance: number }
  | { ok: false; error: string; changes?: OddsChange[] };

export async function placeBetsAction(coupons: CouponRequest[]): Promise<PlaceBetsResult> {
  const token = await getToken();
  if (!token) return { ok: false, error: "Zaloguj się, żeby postawić zakład" };

  try {
    const { bets, balance } = await placeBets(token, coupons);
    refresh();
    return { ok: true, count: bets.length, balance };
  } catch (error) {
    if (!(error instanceof ApiError)) throw error;
    if (error.status === 401) return { ok: false, error: "Sesja wygasła – zaloguj się ponownie" };
    if (error.status === 409) {
      const changes = (error.detail as { changes?: OddsChange[] })?.changes ?? [];
      return {
        ok: false,
        error: "Kursy zmieniły się – sprawdź nowe wartości na kuponie i potwierdź jeszcze raz.",
        changes,
      };
    }
    if (error.status === 422 && error.message.startsWith("Błąd API")) {
      return { ok: false, error: "Sprawdź stawkę i typy na kuponie" };
    }
    return { ok: false, error: error.message };
  }
}
