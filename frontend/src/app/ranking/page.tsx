import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";

import { profitTone } from "@/components/PlayerStatsGrid";
import { BlockSkeleton } from "@/components/Skeleton";
import { getLeaderboard, type PlayerStats } from "@/lib/api";
import { formatPercent, formatSignedPercent, formatSignedPoints } from "@/lib/format";
import { getCurrentUser } from "@/lib/session";

export const metadata: Metadata = { title: "Ranking" };

export default function RankingPage() {
  return (
    <div className="space-y-6">
      <div className="space-y-2">
        <h1 className="text-3xl font-bold tracking-tight text-slate-900">Ranking graczy</h1>
        <p className="text-sm text-slate-600">
          Kolejność według zysku na rozliczonych kuponach. Gracz{" "}
          <span className="font-semibold text-brand-600">AI_Okregowka</span> stawia 10 pkt na
          faworyta modelu w każdym meczu – wyprzedź go, a typujesz lepiej niż sztuczna inteligencja.
        </p>
      </div>
      <Suspense fallback={<BlockSkeleton height="h-[24rem]" />}>
        <Leaderboard />
      </Suspense>
    </div>
  );
}

async function Leaderboard() {
  const [rows, user] = await Promise.all([getLeaderboard(), getCurrentUser().catch(() => null)]);

  if (rows.length === 0) {
    return (
      <p className="rounded-xl border border-slate-200 bg-white p-6 text-slate-500 shadow-sm">
        Nikt jeszcze nie postawił kuponu.{" "}
        <Link href="/" className="font-medium text-brand-600 hover:underline">
          Bądź pierwszy!
        </Link>
      </p>
    );
  }

  return (
    <div className="overflow-x-auto rounded-xl border border-slate-200 shadow-sm">
      <table className="w-full text-sm">
        <thead className="bg-brand-50 text-xs text-slate-500">
          <tr>
            <th className="px-3 py-2 text-left font-normal">#</th>
            <th className="px-3 py-2 text-left font-normal">Gracz</th>
            <th className="px-3 py-2 text-right font-normal">Kupony</th>
            <th className="px-3 py-2 text-right font-normal">Skuteczność</th>
            <th className="px-3 py-2 text-right font-normal">ROI</th>
            <th className="px-3 py-2 text-right font-normal">Zysk</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <Row key={row.username} row={row} isMe={row.username === user?.username} />
          ))}
        </tbody>
      </table>
    </div>
  );
}

const MEDALS: Record<number, string> = { 1: "🥇", 2: "🥈", 3: "🥉" };

function Row({ row, isMe }: { row: PlayerStats; isMe: boolean }) {
  const settled = row.bets_settled > 0;
  return (
    <tr
      className={`border-t border-slate-100 ${
        isMe ? "bg-brand-50" : row.is_bot ? "bg-amber-50/60" : "bg-white"
      } hover:bg-brand-50/60`}
    >
      <td className="px-3 py-2 text-slate-500">
        {(settled && MEDALS[row.position ?? 0]) || row.position}
      </td>
      <td className="px-3 py-2">
        <Link
          href={`/gracze/${encodeURIComponent(row.username)}`}
          className="flex items-center gap-2 font-medium text-slate-900 hover:text-brand-600"
        >
          {row.username}
          {row.is_bot && (
            <span className="rounded bg-amber-400 px-1.5 py-0.5 text-[10px] font-bold text-white">AI</span>
          )}
          {isMe && (
            <span className="rounded bg-brand-500 px-1.5 py-0.5 text-[10px] font-bold text-white">TY</span>
          )}
        </Link>
      </td>
      <td className="px-3 py-2 text-right font-mono">
        {row.bets_settled}
        {row.bets_open > 0 && <span className="text-slate-400"> +{row.bets_open}</span>}
      </td>
      <td className="px-3 py-2 text-right font-mono">
        {row.hit_rate === null ? "–" : formatPercent(row.hit_rate)}
      </td>
      <td className="px-3 py-2 text-right font-mono">{formatSignedPercent(row.roi)}</td>
      <td className={`px-3 py-2 text-right font-mono font-bold ${settled ? profitTone(row.profit) : "text-slate-400"}`}>
        {formatSignedPoints(row.profit)}
      </td>
    </tr>
  );
}
