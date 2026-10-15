import { Suspense } from "react";

import { MatchCard } from "@/components/MatchCard";
import { CardsSkeleton } from "@/components/Skeleton";
import { getMatches, getModel, type Match } from "@/lib/api";
import { formatDay, formatPercent } from "@/lib/format";

export default function HomePage() {
  return (
    <div className="space-y-8">
      <section>
        <h1 className="text-3xl font-bold tracking-tight text-white">Najbliższe mecze</h1>
        <p className="mt-2 text-slate-400">
          Szanse i kursy wyliczone przez model AI na podstawie dotychczasowych wyników ligi.
        </p>
        <Suspense fallback={<div className="mt-3 h-5" />}>
          <ModelBadge />
        </Suspense>
      </section>

      <Suspense fallback={<CardsSkeleton />}>
        <UpcomingMatches />
      </Suspense>
    </div>
  );
}

async function ModelBadge() {
  const model = await getModel();
  const accuracy = model?.metrics.accuracy;
  if (accuracy === undefined) return null;

  return (
    <p className="mt-3 inline-block rounded-full bg-emerald-500/10 px-3 py-1 text-sm text-emerald-300">
      Skuteczność modelu: {formatPercent(accuracy)} trafionych typów 1X2 (test na{" "}
      {model?.metrics.n_test} ostatnich meczach)
    </p>
  );
}

function groupByDay(matches: Match[]) {
  const groups = new Map<string, Match[]>();
  for (const match of matches) {
    const day = match.kickoff_at ? formatDay(match.kickoff_at) : "Termin nieustalony";
    groups.set(day, [...(groups.get(day) ?? []), match]);
  }
  return [...groups];
}

async function UpcomingMatches() {
  const matches = await getMatches({ status: "scheduled" });

  if (matches.length === 0) {
    return (
      <p className="rounded-xl border border-slate-800 bg-slate-900 p-6 text-slate-400">
        Brak zaplanowanych meczów. Dodaj terminarz kolejki poleceniem{" "}
        <code className="text-slate-200">python -m app.jobs import-fixtures …</code>
      </p>
    );
  }

  return (
    <div className="space-y-8">
      {groupByDay(matches).map(([day, dayMatches]) => (
        <section key={day}>
          <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-slate-400">
            {day}
          </h2>
          <div className="grid gap-4 md:grid-cols-2">
            {dayMatches.map((match) => (
              <MatchCard key={match.id} match={match} />
            ))}
          </div>
        </section>
      ))}
    </div>
  );
}
