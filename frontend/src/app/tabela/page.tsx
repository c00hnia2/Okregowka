import type { Metadata } from "next";
import { Suspense } from "react";

import { SeasonPicker } from "@/components/SeasonPicker";
import { BlockSkeleton } from "@/components/Skeleton";
import { TeamLogo } from "@/components/TeamLogo";
import { getSeasons, getStandings } from "@/lib/api";

export const metadata: Metadata = { title: "Tabela" };

export default function StandingsPage({ searchParams }: PageProps<"/tabela">) {
  return (
    <div className="space-y-6">
      <h1 className="text-3xl font-bold tracking-tight text-slate-900">Tabela ligowa</h1>
      <Suspense fallback={<BlockSkeleton height="h-[32rem]" />}>
        {searchParams.then(({ sezon }) => (
          <Standings season={typeof sezon === "string" ? sezon : undefined} />
        ))}
      </Suspense>
    </div>
  );
}

const COLUMNS = ["M", "Z", "R", "P", "Bramki", "+/-", "Pkt"];

async function Standings({ season: requested }: { season?: string }) {
  const seasons = await getSeasons();
  const season = requested && seasons.includes(requested) ? requested : seasons[0];
  if (!season) return <p className="text-slate-500">Brak danych.</p>;

  const rows = (await getStandings(season)) ?? [];

  return (
    <div className="space-y-4">
      <SeasonPicker seasons={seasons} current={season} basePath="/tabela" />
      <div className="overflow-x-auto rounded-xl border border-slate-200 shadow-sm">
        <table className="w-full text-sm">
          <thead className="bg-brand-50 text-xs text-slate-500">
            <tr>
              <th className="px-3 py-2 text-left font-normal">#</th>
              <th className="px-3 py-2 text-left font-normal">Drużyna</th>
              {COLUMNS.map((c) => (
                <th key={c} className="px-2 py-2 text-right font-normal">
                  {c}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.team.id} className="border-t border-slate-100 bg-white hover:bg-brand-50/40">
                <td className="px-3 py-2 text-slate-500">{r.position}</td>
                <td className="px-3 py-2 font-medium text-slate-900">
                  <span className="flex items-center gap-2">
                    <TeamLogo name={r.team.name} size="sm" />
                    {r.team.name}
                  </span>
                </td>
                <td className="px-2 py-2 text-right font-mono">{r.played}</td>
                <td className="px-2 py-2 text-right font-mono">{r.wins}</td>
                <td className="px-2 py-2 text-right font-mono">{r.draws}</td>
                <td className="px-2 py-2 text-right font-mono">{r.losses}</td>
                <td className="px-2 py-2 text-right font-mono">
                  {r.goals_for}:{r.goals_against}
                </td>
                <td className="px-2 py-2 text-right font-mono">
                  {r.goal_difference > 0 ? `+${r.goal_difference}` : r.goal_difference}
                </td>
                <td className="px-2 py-2 text-right font-mono font-bold text-slate-900">{r.points}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="text-xs text-slate-500">
        M – mecze, Z – zwycięstwa, R – remisy, P – porażki. Kolejność: punkty, różnica bramek,
        bramki strzelone.
      </p>
    </div>
  );
}
