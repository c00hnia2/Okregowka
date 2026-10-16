import Link from "next/link";

import type { Bet, BetStatus } from "@/lib/api";
import { BET_STATUS, legPickLabel } from "@/lib/bets";
import { eventsLabel, formatDateTime, formatOdds, formatPoints } from "@/lib/format";

const LEG_ICON: Record<Exclude<BetStatus, "open">, { icon: string; className: string }> = {
  won: { icon: "✓", className: "bg-emerald-500 text-white" },
  lost: { icon: "✕", className: "bg-red-500 text-white" },
  refunded: { icon: "↺", className: "bg-amber-400 text-white" },
};

const BET_BORDER: Record<BetStatus, string> = {
  open: "border-slate-200",
  won: "border-emerald-300",
  lost: "border-slate-200 opacity-80",
  refunded: "border-amber-300",
};

export function BetCard({ bet }: { bet: Bet }) {
  const status = BET_STATUS[bet.status];
  const result = bet.status === "open" ? bet.potential_payout : (bet.payout ?? 0);

  return (
    <article className={`overflow-hidden rounded-xl border bg-white shadow-sm ${BET_BORDER[bet.status]}`}>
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
                  {leg.match.status === "cancelled" && " · mecz odwołany"}
                </p>
                <p className="truncate font-semibold text-slate-900">
                  {leg.match.home_team.name} – {leg.match.away_team.name}
                </p>
                <p className="text-sm text-slate-600">{legPickLabel(leg)}</p>
              </div>
              <div className="flex items-center gap-3">
                <span
                  className={`text-lg font-extrabold italic ${
                    leg.status === "refunded" ? "text-slate-400 line-through" : "text-slate-900"
                  }`}
                >
                  {formatOdds(leg.odds)}
                </span>
                {leg.status !== "open" && (
                  <span
                    title={BET_STATUS[leg.status].label}
                    className={`flex size-6 items-center justify-center rounded-full text-xs font-bold ${LEG_ICON[leg.status].className}`}
                  >
                    {LEG_ICON[leg.status].icon}
                  </span>
                )}
              </div>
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
            {bet.status === "open" ? "Możliwa wygrana" : bet.status === "refunded" ? "Zwrot" : "Wygrana"}
          </p>
          <p
            className={`font-mono font-semibold ${
              bet.status === "lost" ? "text-slate-400" : "text-emerald-600"
            }`}
          >
            {formatPoints(result)}
          </p>
        </div>
      </footer>
    </article>
  );
}
