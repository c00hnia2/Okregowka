import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";

import { GoalLinesTable } from "@/components/GoalLinesTable";
import { OddsRow } from "@/components/OddsRow";
import { ProbabilityBar } from "@/components/ProbabilityBar";
import { BlockSkeleton } from "@/components/Skeleton";
import { getMatch } from "@/lib/api";
import { formatDateTime, formatGoals, formatPercent } from "@/lib/format";

export default function MatchPage({ params }: PageProps<"/mecze/[id]">) {
  return (
    <div className="space-y-6">
      <Link href="/" className="text-sm text-slate-400 hover:text-white">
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

  return (
    <article className="space-y-6">
      <header className="rounded-xl border border-slate-800 bg-slate-900 p-6 text-center">
        <p className="text-sm text-slate-400">
          Sezon {match.season}
          {match.round !== null && ` · Kolejka ${match.round}`}
          {match.kickoff_at && ` · ${formatDateTime(match.kickoff_at)}`}
        </p>
        <div className="mt-4 grid grid-cols-[1fr_auto_1fr] items-center gap-4">
          <h1 className="text-right text-xl font-bold text-white sm:text-2xl">
            {match.home_team.name}
          </h1>
          <span className="rounded-lg bg-slate-800 px-4 py-2 font-mono text-2xl text-white">
            {finished ? `${match.home_goals} : ${match.away_goals}` : "vs"}
          </span>
          <h1 className="text-left text-xl font-bold text-white sm:text-2xl">
            {match.away_team.name}
          </h1>
        </div>
      </header>

      {p ? (
        <div className="grid gap-6 md:grid-cols-2">
          <section className="space-y-4 rounded-xl border border-slate-800 bg-slate-900 p-5">
            <h2 className="font-semibold text-white">Wynik meczu (1X2)</h2>
            <ProbabilityBar home={p.p_home} draw={p.p_draw} away={p.p_away} />
            <OddsRow prediction={p} />
            <dl className="grid grid-cols-3 gap-2 text-center text-sm">
              <Stat label="Gospodarz" value={formatPercent(p.p_home)} />
              <Stat label="Remis" value={formatPercent(p.p_draw)} />
              <Stat label="Gość" value={formatPercent(p.p_away)} />
            </dl>
          </section>

          <section className="space-y-4 rounded-xl border border-slate-800 bg-slate-900 p-5">
            <h2 className="font-semibold text-white">Bramki</h2>
            <dl className="grid grid-cols-3 gap-2 text-center text-sm">
              <Stat label="xG gospodarz" value={formatGoals(p.home_xg)} />
              <Stat label="xG łącznie" value={formatGoals(p.total_xg)} />
              <Stat label="xG gość" value={formatGoals(p.away_xg)} />
            </dl>
            <GoalLinesTable lines={p.goal_lines} />
          </section>

          <p className="text-xs text-slate-500 md:col-span-2">
            Wersja modelu: {p.model_version}. xG to średnia liczba goli, jakiej model spodziewa
            się po każdej drużynie. „Over 4.5” oznacza co najmniej 5 goli w meczu.
          </p>
        </div>
      ) : (
        <p className="rounded-xl border border-slate-800 bg-slate-900 p-6 text-slate-400">
          Model nie wyliczał predykcji dla tego meczu.
        </p>
      )}
    </article>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-lg bg-slate-800/60 p-2">
      <dt className="text-xs text-slate-400">{label}</dt>
      <dd className="font-mono text-lg text-slate-100">{value}</dd>
    </div>
  );
}
