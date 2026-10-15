import Link from "next/link";

import { OddsRow } from "@/components/OddsRow";
import { ProbabilityBar } from "@/components/ProbabilityBar";
import type { Match } from "@/lib/api";
import { formatGoals, formatTime } from "@/lib/format";

export function MatchCard({ match }: { match: Match }) {
  const p = match.prediction;
  const finished = match.status === "finished";

  return (
    <Link
      href={`/mecze/${match.id}`}
      className="block rounded-xl border border-slate-800 bg-slate-900 p-4 transition hover:border-emerald-600/60 hover:bg-slate-900/70"
    >
      <div className="mb-3 flex items-center justify-between text-xs text-slate-400">
        <span>{match.kickoff_at ? formatTime(match.kickoff_at) : "termin nieustalony"}</span>
        {match.round !== null && <span>Kolejka {match.round}</span>}
      </div>

      <div className="mb-4 grid grid-cols-[1fr_auto_1fr] items-center gap-3">
        <span className="text-right font-semibold text-slate-100">{match.home_team.name}</span>
        <span className="rounded-md bg-slate-800 px-2 py-1 font-mono text-sm text-slate-300">
          {finished ? `${match.home_goals} : ${match.away_goals}` : "vs"}
        </span>
        <span className="font-semibold text-slate-100">{match.away_team.name}</span>
      </div>

      {p ? (
        <div className="space-y-3">
          <ProbabilityBar home={p.p_home} draw={p.p_draw} away={p.p_away} />
          {!finished && <OddsRow prediction={p} />}
          {p.total_xg !== null && (
            <p className="text-center text-xs text-slate-400">
              Oczekiwane gole: {formatGoals(p.home_xg)} – {formatGoals(p.away_xg)} (łącznie{" "}
              {formatGoals(p.total_xg)})
            </p>
          )}
        </div>
      ) : (
        !finished && <p className="text-center text-sm text-slate-500">Brak predykcji modelu</p>
      )}
    </Link>
  );
}
