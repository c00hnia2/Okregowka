"use client";

import Link from "next/link";
import { useRef, useState, useTransition } from "react";

import { placeBetsAction } from "@/app/actions/bets";
import type { CouponRequest, LegRequest } from "@/lib/api";
import { eventsLabel, formatOdds, formatPoints } from "@/lib/format";
import {
  accumulatorOdds,
  applyOddsChanges,
  clearPicks,
  parseCents,
  payoutCents,
  removePick,
  setMode,
  useBetSlip,
  type SlipMode,
  type SlipPick,
} from "@/lib/slip";

type Props = {
  /** null = gracz niezalogowany */
  balance: number | null;
  loading?: boolean;
};

type Message = { tone: "error" | "success"; text: string };

const QUICK_STAKES = [10, 50, 100];
const MIN_STAKE_CENTS = 100;

function toLeg(p: SlipPick): LegRequest {
  return { match_id: p.matchId, market: p.market, selection: p.selection, line: p.line, odds: p.odds };
}

export function BetSlip({ balance, loading = false }: Props) {
  const { picks, mode: chosenMode } = useBetSlip();
  const [stake, setStake] = useState("10");
  const [message, setMessage] = useState<Message | null>(null);
  const [pending, startTransition] = useTransition();
  const submitting = useRef(false);
  const [mobileOpen, setMobileOpen] = useState(false);

  const mode: SlipMode = picks.length < 2 ? "single" : chosenMode;
  const parsedCents = parseCents(stake);
  const stakeCents = parsedCents !== null && parsedCents >= MIN_STAKE_CENTS ? parsedCents : 0;
  const validStake = stakeCents > 0;
  const stakeValue = stakeCents / 100;
  const totalOdds = accumulatorOdds(picks);
  const totalStakeCents = mode === "acca" ? stakeCents : stakeCents * picks.length;
  const payout =
    (mode === "acca"
      ? payoutCents(stakeCents, totalOdds)
      : picks.reduce((sum, p) => sum + payoutCents(stakeCents, p.odds), 0)) / 100;
  const tooMuch = balance !== null && totalStakeCents > Math.round(balance * 100);

  function submit() {
    // `pending` updates only after a re-render, so a fast double-click would submit twice.
    if (submitting.current) return;
    submitting.current = true;

    const coupons: CouponRequest[] =
      mode === "acca"
        ? [{ stake: stakeValue, legs: picks.map(toLeg) }]
        : picks.map((p) => ({ stake: stakeValue, legs: [toLeg(p)] }));

    startTransition(async () => {
      try {
        const result = await placeBetsAction(coupons);
        if (result.ok) {
          clearPicks();
          setMessage({
            tone: "success",
            text:
              result.count === 1
                ? `Kupon przyjęty! Saldo: ${formatPoints(result.balance)} pkt.`
                : `Przyjęto kupony: ${result.count}. Saldo: ${formatPoints(result.balance)} pkt.`,
          });
        } else {
          if (result.changes?.length) applyOddsChanges(result.changes);
          setMessage({ tone: "error", text: result.error });
        }
      } finally {
        submitting.current = false;
      }
    });
  }

  const content = (
    <div className="flex max-h-full flex-col">
      <div className="flex items-center justify-between border-b border-slate-100 px-4 py-3">
        <h2 className="font-semibold text-slate-900">
          Kupon
          {picks.length > 0 && (
            <span className="ml-2 text-sm font-normal text-slate-500">{eventsLabel(picks.length)}</span>
          )}
        </h2>
        {picks.length > 0 && (
          <button
            type="button"
            onClick={() => {
              clearPicks();
              setMessage(null);
            }}
            className="text-xs text-slate-500 hover:text-red-600"
          >
            Wyczyść
          </button>
        )}
      </div>

      <div className="grid grid-cols-2 border-b border-slate-100 text-sm font-semibold">
        {(["single", "acca"] as const).map((m) => (
          <button
            key={m}
            type="button"
            disabled={m === "acca" && picks.length < 2}
            onClick={() => setMode(m)}
            className={`border-b-2 py-2.5 transition disabled:cursor-not-allowed disabled:text-slate-300 ${
              mode === m
                ? "border-slate-900 text-slate-900"
                : "border-transparent text-slate-500 hover:text-slate-900"
            }`}
          >
            {m === "single" ? "Pojedyncze" : "AKO"}
          </button>
        ))}
      </div>

      <div className="min-h-0 flex-1 overflow-y-auto">
        {picks.length === 0 ? (
          <p className="px-4 py-8 text-center text-sm text-slate-500">
            Kliknij kurs przy meczu, żeby dodać zdarzenie do kuponu.
          </p>
        ) : (
          <ul className="divide-y divide-slate-100">
            {picks.map((p) => (
              <li key={p.key} className="px-4 py-3">
                <div className="flex items-start justify-between gap-2">
                  <p className="truncate text-xs text-slate-500">{p.matchLabel}</p>
                  <button
                    type="button"
                    aria-label="Usuń z kuponu"
                    onClick={() => removePick(p.key)}
                    className="-mt-0.5 text-slate-400 hover:text-red-600"
                  >
                    ✕
                  </button>
                </div>
                <div className="mt-1 flex items-end justify-between gap-2">
                  <div className="min-w-0">
                    <p className="truncate font-semibold text-slate-900">{p.label}</p>
                    <p className="text-xs text-slate-500">{p.marketLabel}</p>
                  </div>
                  <p className="text-lg font-extrabold italic text-slate-900">{formatOdds(p.odds)}</p>
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>

      {picks.length > 0 && (
        <div className="space-y-3 border-t border-slate-100 bg-slate-50/60 px-4 py-4">
          <div className="flex items-center gap-2">
            <label className="flex flex-1 items-center rounded-lg border border-slate-300 bg-white px-3 focus-within:border-brand-500 focus-within:ring-2 focus-within:ring-brand-100">
              <span className="sr-only">Stawka</span>
              <input
                type="text"
                inputMode="decimal"
                autoComplete="off"
                placeholder="0,00"
                value={stake}
                onChange={(e) => setStake(e.target.value)}
                className="w-full bg-transparent py-2 font-mono text-slate-900 outline-none"
              />
              <span className="text-sm text-slate-500">pkt</span>
            </label>
            {mode === "acca" && (
              <span className="rounded-lg bg-brand-500 px-3 py-2 font-extrabold italic text-white">
                {formatOdds(totalOdds)}
              </span>
            )}
          </div>
          <div className="flex gap-2">
            {QUICK_STAKES.map((value) => (
              <button
                key={value}
                type="button"
                onClick={() => setStake(String(value))}
                className="flex-1 rounded-md border border-slate-200 bg-white py-1 text-xs text-slate-700 hover:border-brand-300"
              >
                {value}
              </button>
            ))}
          </div>

          {mode === "single" && picks.length > 1 && (
            <p className="text-xs text-slate-500">
              Stawka za każde zdarzenie · łącznie {formatPoints(totalStakeCents / 100)} pkt
            </p>
          )}
          <div className="flex items-baseline justify-between">
            <span className="text-sm text-slate-600">Potencjalna wygrana:</span>
            <span className="font-mono text-xl font-bold text-emerald-600">
              {formatPoints(payout)} pkt
            </span>
          </div>

          {message && (
            <p
              role={message.tone === "error" ? "alert" : "status"}
              className={`rounded-lg px-3 py-2 text-sm ${
                message.tone === "error" ? "bg-red-50 text-red-700" : "bg-emerald-50 text-emerald-700"
              }`}
            >
              {message.text}
            </p>
          )}

          {balance === null && !loading ? (
            <Link
              href="/logowanie"
              className="block w-full rounded-lg bg-brand-500 py-2.5 text-center font-semibold text-white hover:bg-brand-600"
            >
              Zaloguj się, żeby obstawić
            </Link>
          ) : (
            <button
              type="button"
              onClick={submit}
              disabled={pending || loading || !validStake || tooMuch}
              className="w-full rounded-lg bg-brand-500 py-2.5 font-semibold text-white transition hover:bg-brand-600 disabled:opacity-50"
            >
              {pending
                ? "Chwileczkę…"
                : tooMuch
                  ? `Za mało punktów (masz ${formatPoints(balance ?? 0)})`
                  : "Obstaw"}
            </button>
          )}
        </div>
      )}

      {picks.length === 0 && message?.tone === "success" && (
        <p role="status" className="mx-4 mb-4 rounded-lg bg-emerald-50 px-3 py-2 text-sm text-emerald-700">
          {message.text}{" "}
          <Link href="/zaklady" className="font-medium underline">
            Moje zakłady
          </Link>
        </p>
      )}
    </div>
  );

  return (
    <>
      <aside className="hidden lg:block">
        <div className="sticky top-6 flex max-h-[calc(100vh-3rem)] flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
          {content}
        </div>
      </aside>

      {(picks.length > 0 || mobileOpen) && (
        <div className="fixed inset-x-0 bottom-0 z-40 lg:hidden">
          {mobileOpen ? (
            <div className="flex max-h-[80vh] flex-col rounded-t-2xl border-t border-slate-200 bg-white shadow-2xl">
              <button
                type="button"
                onClick={() => setMobileOpen(false)}
                className="py-2 text-center text-xs text-slate-500"
              >
                Zwiń kupon ▾
              </button>
              {content}
            </div>
          ) : (
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="flex w-full items-center justify-between bg-brand-500 px-5 py-3 text-white shadow-2xl"
            >
              <span className="font-semibold">Kupon · {eventsLabel(picks.length)}</span>
              <span className="font-extrabold italic">
                {mode === "acca" ? formatOdds(totalOdds) : "▴"}
              </span>
            </button>
          )}
        </div>
      )}
    </>
  );
}
