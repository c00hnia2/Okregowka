import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";

import { BetCard } from "@/components/BetCard";
import { PlayerStatsGrid } from "@/components/PlayerStatsGrid";
import { BlockSkeleton } from "@/components/Skeleton";
import { getPlayer } from "@/lib/api";
import { formatDateTime } from "@/lib/format";

export async function generateMetadata({ params }: PageProps<"/gracze/[username]">): Promise<Metadata> {
  const { username } = await params;
  return { title: decodeURIComponent(username) };
}

export default function PlayerPage({ params }: PageProps<"/gracze/[username]">) {
  return (
    <Suspense fallback={<BlockSkeleton height="h-[32rem]" />}>
      {params.then(({ username }) => (
        <Profile username={decodeURIComponent(username)} />
      ))}
    </Suspense>
  );
}

async function Profile({ username }: { username: string }) {
  const profile = await getPlayer(username);
  if (!profile) notFound();
  const { stats } = profile;

  return (
    <div className="space-y-8">
      <div className="space-y-1">
        <Link href="/ranking" className="text-sm text-brand-600 hover:underline">
          ← Ranking
        </Link>
        <h1 className="flex items-center gap-3 text-3xl font-bold tracking-tight text-slate-900">
          {stats.username}
          {stats.is_bot && (
            <span className="rounded-md bg-amber-400 px-2 py-0.5 text-sm font-bold text-white">AI</span>
          )}
        </h1>
        <p className="text-sm text-slate-500">
          {stats.is_bot
            ? "Gracz prowadzony przez model: 10 pkt na najbardziej prawdopodobny wynik każdego meczu."
            : `W grze od ${formatDateTime(profile.member_since)}`}
        </p>
      </div>

      <PlayerStatsGrid stats={stats} />

      <section className="space-y-3">
        <h2 className="font-semibold text-slate-900">
          {stats.is_bot ? "Kupony" : "Ostatnie rozliczone kupony"}
        </h2>
        {profile.recent_bets.length === 0 ? (
          <p className="text-sm text-slate-500">
            {stats.is_bot
              ? "Model nie obstawił jeszcze żadnego meczu."
              : "Brak rozliczonych kuponów. Otwarte kupony są widoczne dopiero po rozliczeniu."}
          </p>
        ) : (
          profile.recent_bets.map((bet) => <BetCard key={bet.id} bet={bet} />)
        )}
      </section>
    </div>
  );
}
