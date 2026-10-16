import { Suspense } from "react";

import { MatchCard } from "@/components/MatchCard";
import { CardsSkeleton } from "@/components/Skeleton";
import { getMatches, type Match } from "@/lib/api";
import { formatDay } from "@/lib/format";

export default function HomePage() {
  return (
    <Suspense fallback={<CardsSkeleton />}>
      <UpcomingMatches />
    </Suspense>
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
      <p className="rounded-xl border border-slate-200 bg-white shadow-sm p-6 text-slate-500">
        Brak zaplanowanych meczów. Dodaj terminarz kolejki poleceniem{" "}
        <code className="text-slate-800">python -m app.jobs import-fixtures …</code>
      </p>
    );
  }

  return (
    <div className="space-y-8">
      {groupByDay(matches).map(([day, dayMatches]) => (
        <section key={day}>
          <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-slate-500">
            {day}
          </h2>
          <div className="space-y-3">
            {dayMatches.map((match) => (
              <MatchCard key={match.id} match={match} />
            ))}
          </div>
        </section>
      ))}
    </div>
  );
}
