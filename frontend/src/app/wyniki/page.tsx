import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";

import { SeasonPicker } from "@/components/SeasonPicker";
import { BlockSkeleton } from "@/components/Skeleton";
import { getMatches, getSeasons } from "@/lib/api";

export const metadata: Metadata = { title: "Wyniki" };

export default function ResultsPage({ searchParams }: PageProps<"/wyniki">) {
  return (
    <div className="space-y-6">
      <h1 className="text-3xl font-bold tracking-tight text-slate-900">Wyniki</h1>
      <Suspense fallback={<BlockSkeleton height="h-96" />}>
        {searchParams.then(({ sezon }) => (
          <Results season={typeof sezon === "string" ? sezon : undefined} />
        ))}
      </Suspense>
    </div>
  );
}

async function Results({ season: requested }: { season?: string }) {
  const seasons = await getSeasons();
  const season = requested && seasons.includes(requested) ? requested : seasons[0];
  if (!season) return <p className="text-slate-500">Brak rozegranych meczów.</p>;

  const matches = await getMatches({ season, status: "finished", limit: 500 });

  return (
    <div className="space-y-4">
      <SeasonPicker seasons={seasons} current={season} basePath="/wyniki" />
      {matches.length === 0 && <p className="text-slate-500">W tym sezonie nie rozegrano jeszcze meczów.</p>}
      <div className="overflow-hidden rounded-xl border border-slate-200 shadow-sm">
        <table className="w-full text-sm">
          <tbody>
            {matches.map((m) => (
              <tr key={m.id} className="border-b border-slate-100 bg-white last:border-0 hover:bg-brand-50/40">
                <td className="w-[42%] px-3 py-2 text-right">
                  <Link href={`/mecze/${m.id}`}>{m.home_team.name}</Link>
                </td>
                <td className="px-2 py-2 text-center font-mono font-semibold text-slate-900">
                  {m.home_goals} : {m.away_goals}
                </td>
                <td className="w-[42%] px-3 py-2">
                  <Link href={`/mecze/${m.id}`}>{m.away_team.name}</Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="text-xs text-slate-500">Od najnowszego meczu, w kolejności z arkusza wyników.</p>
    </div>
  );
}
