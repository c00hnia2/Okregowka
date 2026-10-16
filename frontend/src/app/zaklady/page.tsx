import type { Metadata } from "next";
import Link from "next/link";
import { redirect } from "next/navigation";
import { Suspense } from "react";

import { BetCard } from "@/components/BetCard";
import { PlayerStatsGrid } from "@/components/PlayerStatsGrid";
import { BlockSkeleton } from "@/components/Skeleton";
import { formatPoints } from "@/lib/format";
import { getCurrentBets, getCurrentStats } from "@/lib/session";

export const metadata: Metadata = { title: "Moje zakłady" };

export default function BetsPage() {
  return (
    <div className="space-y-6">
      <h1 className="text-3xl font-bold tracking-tight text-slate-900">Moje zakłady</h1>
      <Suspense fallback={<BlockSkeleton />}>
        <BetsList />
      </Suspense>
    </div>
  );
}

async function BetsList() {
  const [bets, stats] = await Promise.all([getCurrentBets(), getCurrentStats()]);
  if (!bets || !stats) redirect("/logowanie?next=/zaklady");

  if (bets.length === 0) {
    return (
      <p className="rounded-xl border border-slate-200 bg-white p-6 text-slate-500 shadow-sm">
        Nie masz jeszcze żadnych zakładów.{" "}
        <Link href="/" className="font-medium text-brand-600 hover:underline">
          Wybierz mecze
        </Link>{" "}
        i klikaj kursy – trafią na kupon po prawej.
      </p>
    );
  }

  const open = bets.filter((b) => b.status === "open");
  const settled = bets.filter((b) => b.status !== "open");
  const inPlay = open.reduce((sum, b) => sum + b.stake, 0);

  return (
    <div className="space-y-8">
      <section className="space-y-3">
        <div className="flex items-baseline justify-between">
          <h2 className="font-semibold text-slate-900">Twoje statystyki</h2>
          <Link
            href={`/gracze/${encodeURIComponent(stats.username)}`}
            className="text-sm text-brand-600 hover:underline"
          >
            Profil publiczny →
          </Link>
        </div>
        <PlayerStatsGrid stats={stats} />
      </section>

      <section className="space-y-3">
        <h2 className="flex items-baseline justify-between font-semibold text-slate-900">
          W grze ({open.length})
          {open.length > 0 && (
            <span className="text-sm font-normal text-slate-500">
              postawione: {formatPoints(inPlay)} pkt
            </span>
          )}
        </h2>
        {open.length === 0 ? (
          <p className="text-sm text-slate-500">Brak otwartych zakładów.</p>
        ) : (
          open.map((bet) => <BetCard key={bet.id} bet={bet} />)
        )}
      </section>

      {settled.length > 0 && (
        <section className="space-y-3">
          <h2 className="font-semibold text-slate-900">Rozliczone ({settled.length})</h2>
          {settled.map((bet) => (
            <BetCard key={bet.id} bet={bet} />
          ))}
        </section>
      )}
    </div>
  );
}
