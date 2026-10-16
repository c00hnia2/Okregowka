import type { Metadata } from "next";
import Link from "next/link";
import { redirect } from "next/navigation";
import { Suspense } from "react";

import { BlockSkeleton } from "@/components/Skeleton";
import type { Bet } from "@/lib/api";
import { BET_STATUS, legPickLabel } from "@/lib/bets";
import { eventsLabel, formatDateTime, formatOdds, formatPoints } from "@/lib/format";
import { getCurrentBets } from "@/lib/session";

export const metadata: Metadata = { title: "Moje zakłady" };

export default function BetsPage() {
  return (
    <div className="space-y-6">
      <h1 className="text-3xl font-bold tracking-tight text-slate-900">Moje zakłady</h1>
      <Suspense fallback={<BlockSkeleton />}>
        <BetsList />
      </Suspense>
    </div>
  );
}

async function BetsList() {
  const bets = await getCurrentBets();
  if (!bets) redirect("/logowanie?next=/zaklady");

  if (bets.length === 0) {
    return (
      <p className="rounded-xl border border-slate-200 bg-white p-6 text-slate-500 shadow-sm">
        Nie masz jeszcze żadnych zakładów.{" "}
        <Link href="/" className="font-medium text-brand-600 hover:underline">
          Wybierz mecze
        </Link>{" "}
        i klikaj kursy – trafią na kupon po prawej.
      </p>
    );
  }

  const open = bets.filter((b) => b.status === "open");
  const settled = bets.filter((b) => b.status !== "open");
  const inPlay = open.reduce((sum, b) => sum + b.stake, 0);

  return (
    <div className="space-y-8">
      <section className="space-y-3">
        <h2 className="flex items-baseline justify-between font-semibold text-slate-900">
          W grze ({open.length})
          {open.length > 0 && (
            <span className="text-sm font-normal text-slate-500">
              postawione: {formatPoints(inPlay)} pkt
            </span>
          )}
        </h2>
        {open.length === 0 ? (
          <p className="text-sm text-slate-500">Brak otwartych zakładów.</p>
        ) : (
          open.map((bet) => <BetRow key={bet.id} bet={bet} />)
        )}
      </section>

      {settled.length > 0 && (
        <section className="space-y-3">
          <h2 className="font-semibold text-slate-900">Rozliczone ({settled.length})</h2>
          {settled.map((bet) => (
            <BetRow key={bet.id} bet={bet} />
          ))}
        </section>
      )}
    </div>
  );
}

function BetRow({ bet }: { bet: Bet }) {
  const status = BET_STATUS[bet.status];
  const result = bet.status === "open" ? bet.potential_payout : (bet.payout ?? 0);

  return (
    <article className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
      <header className="flex items-center justify-between gap-3 border-b border-slate-100 bg-slate-50/60 px-5 py-2 text-xs text-slate-500">
        <span>
          <span className="font-semibold text-slate-700">
            {bet.kind === "acca" ? `AKO · ${eventsLabel(bet.legs.length)}` : "Pojedynczy"}
          </span>{" "}
          · postawiony {formatDateTime(bet.placed_at)}
        </span>
        <span className={`rounded-full px-3 py-0.5 font-semibold ${status.className}`}>
          {status.label}
        </span>
      </header>

      <ul className="divide-y divide-slate-100">
        {bet.legs.map((leg) => (
          <li key={leg.id}>
            <Link
              href={`/mecze/${leg.match.id}`}
              className="flex items-center justify-between gap-4 px-5 py-3 transition hover:bg-brand-50/50"
            >
              <div className="min-w-0">
                <p className="text-xs text-slate-500">
                  {leg.match.kickoff_at ? formatDateTime(leg.match.kickoff_at) : "termin nieustalony"}
                  {leg.match.status === "finished" &&
                    ` · wynik ${leg.match.home_goals}:${leg.match.away_goals}`}
                </p>
                <p className="truncate font-semibold text-slate-900">
                  {leg.match.home_team.name} – {leg.match.away_team.name}
                </p>
                <p className="text-sm text-slate-600">{legPickLabel(leg)}</p>
              </div>
              <span className="text-lg font-extrabold italic text-slate-900">
                {formatOdds(leg.odds)}
              </span>
            </Link>
          </li>
        ))}
      </ul>

      <footer className="flex flex-wrap items-center justify-end gap-6 border-t border-slate-100 px-5 py-3 text-right">
        {bet.kind === "acca" && (
          <div>
            <p className="text-xs text-slate-500">Kurs łączny</p>
            <p className="font-extrabold italic text-brand-600">{formatOdds(bet.odds)}</p>
          </div>
        )}
        <div>
          <p className="text-xs text-slate-500">Stawka</p>
          <p className="font-mono font-semibold text-slate-900">{formatPoints(bet.stake)}</p>
        </div>
        <div>
          <p className="text-xs text-slate-500">
            {bet.status === "open" ? "Możliwa wygrana" : "Wypłata"}
          </p>
          <p className="font-mono font-semibold text-emerald-600">{formatPoints(result)}</p>
        </div>
      </footer>
    </article>
  );
}
