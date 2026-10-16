import Link from "next/link";

import { OddsRow } from "@/components/OddsRow";
import { SelectableOdds } from "@/components/SelectableOdds";
import { TeamLogo } from "@/components/TeamLogo";
import type { Match } from "@/lib/api";
import { formatGoals, formatShortDay, formatTime } from "@/lib/format";

export function MatchCard({ match }: { match: Match }) {
  const p = match.prediction;
  const finished = match.status === "finished";
  const info = { id: match.id, homeLabel: match.home_team.name, awayLabel: match.away_team.name };

  return (
    <div className="rounded-2xl border border-slate-200 bg-white px-4 py-3 shadow-sm transition hover:border-brand-300 hover:shadow-md">
      <Link href={`/mecze/${match.id}`} className="block">
        <div className="flex items-center justify-between text-xs text-slate-500">
          <span>Okręgówka{match.round !== null && ` • Kolejka ${match.round}`}</span>
          {p?.total_xg != null && (
            <span>
              xG {formatGoals(p.home_xg)} – {formatGoals(p.away_xg)}
            </span>
          )}
        </div>

        <div className="my-2 grid grid-cols-[1fr_auto_1fr] items-center gap-3 sm:gap-5">
          <span className="flex items-center justify-end gap-2 text-right text-base font-bold text-slate-900 sm:text-lg">
            {match.home_team.name}
            <TeamLogo name={match.home_team.name} />
          </span>
          <span className="min-w-16 text-center text-xs leading-tight text-slate-500">
            {finished ? (
              <span className="font-mono text-lg font-bold text-slate-900">
                {match.home_goals} : {match.away_goals}
              </span>
            ) : match.kickoff_at ? (
              <>
                <span className="block capitalize">{formatShortDay(match.kickoff_at)}</span>
                <span className="block text-sm font-semibold text-slate-700">
                  {formatTime(match.kickoff_at)}
                </span>
              </>
            ) : (
              "termin nieustalony"
            )}
          </span>
          <span className="flex items-center gap-2 text-base font-bold text-slate-900 sm:text-lg">
            <TeamLogo name={match.away_team.name} />
            {match.away_team.name}
          </span>
        </div>
      </Link>

      {p && !finished ? (
        match.betting_open ? (
          <SelectableOdds match={info} prediction={p} />
        ) : (
          <OddsRow prediction={p} homeLabel={info.homeLabel} awayLabel={info.awayLabel} />
        )
      ) : (
        !finished && <p className="text-center text-sm text-slate-400">Brak predykcji modelu</p>
      )}
    </div>
  );
}
