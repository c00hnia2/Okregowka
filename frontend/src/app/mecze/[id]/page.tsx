import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";

import { GoalLinesTable } from "@/components/GoalLinesTable";
import { OddsRow } from "@/components/OddsRow";
import { ProbabilityBar } from "@/components/ProbabilityBar";
import { SelectableGoalLines, SelectableOdds } from "@/components/SelectableOdds";
import { BlockSkeleton } from "@/components/Skeleton";
import { TeamLogo } from "@/components/TeamLogo";
import { getMatch } from "@/lib/api";
import { formatDateTime, formatGoals } from "@/lib/format";

export default function MatchPage({ params }: PageProps<"/mecze/[id]">) {
  return (
    <div className="space-y-6">
      <Link href="/" className="text-sm text-slate-500 hover:text-brand-600">
        ← Wróć do meczów
      </Link>
      <Suspense fallback={<BlockSkeleton height="h-96" />}>
        {params.then(({ id }) => (
          <MatchDetails id={Number(id)} />
        ))}
      </Suspense>
    </div>
  );
}

async function MatchDetails({ id }: { id: number }) {
  const match = Number.isInteger(id) ? await getMatch(id) : null;
  if (!match) notFound();

  const p = match.prediction;
  const finished = match.status === "finished";
  const info = { id: match.id, homeLabel: match.home_team.name, awayLabel: match.away_team.name };

  return (
    <article className="space-y-6">
      <header className="rounded-xl border border-brand-100 bg-brand-50/60 p-6 text-center">
        <p className="text-sm text-slate-500">
          Sezon {match.season}
          {match.round !== null && ` · Kolejka ${match.round}`}
          {match.kickoff_at && ` · ${formatDateTime(match.kickoff_at)}`}
        </p>
        <div className="mt-4 grid grid-cols-[1fr_auto_1fr] items-center gap-4">
          <div className="flex flex-col items-center gap-2">
            <TeamLogo name={match.home_team.name} size="lg" />
            <h1 className="text-xl font-bold text-slate-900 sm:text-2xl">{match.home_team.name}</h1>
          </div>
          <span className="rounded-lg bg-white px-4 py-2 font-mono text-2xl text-slate-900 shadow-sm">
            {finished ? `${match.home_goals} : ${match.away_goals}` : "vs"}
          </span>
          <div className="flex flex-col items-center gap-2">
            <TeamLogo name={match.away_team.name} size="lg" />
            <h1 className="text-xl font-bold text-slate-900 sm:text-2xl">{match.away_team.name}</h1>
          </div>
        </div>
      </header>

      {p ? (
        <div className="space-y-6">
          <div className="grid gap-6 md:grid-cols-2">
            <section className="space-y-4 rounded-xl border border-slate-200 bg-white shadow-sm p-5">
              <h2 className="font-semibold text-slate-900">Wynik meczu (1X2)</h2>
              <ProbabilityBar home={p.p_home} draw={p.p_draw} away={p.p_away} />
              {match.betting_open ? (
                <SelectableOdds match={info} prediction={p} />
              ) : (
                <OddsRow prediction={p} homeLabel={info.homeLabel} awayLabel={info.awayLabel} />
              )}
            </section>

            <section className="space-y-4 rounded-xl border border-slate-200 bg-white shadow-sm p-5">
              <h2 className="font-semibold text-slate-900">Bramki</h2>
              <dl className="grid grid-cols-3 gap-2 text-center text-sm">
                <Stat label="xG gospodarz" value={formatGoals(p.home_xg)} />
                <Stat label="xG łącznie" value={formatGoals(p.total_xg)} />
                <Stat label="xG gość" value={formatGoals(p.away_xg)} />
              </dl>
              {match.betting_open ? (
                <SelectableGoalLines match={info} lines={p.goal_lines} />
              ) : (
                <GoalLinesTable lines={p.goal_lines} />
              )}
            </section>
          </div>

          <p className="rounded-lg bg-slate-50 px-4 py-3 text-sm text-slate-500">
            {match.betting_open
              ? "Kliknij kurs, żeby dodać typ do kuponu."
              : finished
                ? "Mecz zakończony."
                : match.status === "cancelled"
                  ? "Mecz odwołany – zakłady są zamknięte."
                  : "Mecz już się rozpoczął – zakłady są zamknięte."}
          </p>

          <p className="text-xs text-slate-500">
            Wersja modelu: {p.model_version}. xG to średnia liczba goli, jakiej model spodziewa
            się po każdej drużynie. „Over 4.5” oznacza co najmniej 5 goli w meczu.
          </p>
        </div>
      ) : (
        <p className="rounded-xl border border-slate-200 bg-white shadow-sm p-6 text-slate-500">
          Model nie wyliczał predykcji dla tego meczu.
        </p>
      )}
    </article>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-lg bg-slate-50 p-2">
      <dt className="text-xs text-slate-500">{label}</dt>
      <dd className="font-mono text-lg text-slate-900">{value}</dd>
    </div>
  );
}
