import type { PlayerStats } from "@/lib/api";
import { formatOdds, formatPercent, formatPoints, formatSignedPercent, formatSignedPoints } from "@/lib/format";

function Tile({ label, value, hint, tone }: { label: string; value: string; hint?: string; tone?: string }) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white px-4 py-3 shadow-sm">
      <p className="text-xs text-slate-500">{label}</p>
      <p className={`mt-1 font-mono text-xl font-bold ${tone ?? "text-slate-900"}`}>{value}</p>
      {hint && <p className="text-xs text-slate-400">{hint}</p>}
    </div>
  );
}

export function profitTone(value: number) {
  return value > 0 ? "text-emerald-600" : value < 0 ? "text-red-600" : "text-slate-900";
}

export function PlayerStatsGrid({ stats }: { stats: PlayerStats }) {
  return (
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
      <Tile
        label="Miejsce w rankingu"
        value={stats.position === null ? "–" : `#${stats.position}`}
        hint={stats.position === null ? "po pierwszym kuponie" : undefined}
      />
      <Tile
        label="Zysk"
        value={`${formatSignedPoints(stats.profit)} pkt`}
        hint={`ROI ${formatSignedPercent(stats.roi)}`}
        tone={profitTone(stats.profit)}
      />
      <Tile
        label="Skuteczność"
        value={stats.hit_rate === null ? "–" : formatPercent(stats.hit_rate)}
        hint={`${stats.bets_won} z ${stats.bets_won + stats.bets_lost} kuponów`}
      />
      <Tile
        label="Kupony"
        value={String(stats.bets_settled + stats.bets_open)}
        hint={`${stats.bets_open} w grze · ${stats.bets_settled} rozliczonych`}
      />
      <Tile label="Postawione (rozliczone)" value={`${formatPoints(stats.staked)} pkt`} />
      <Tile label="Wypłacone" value={`${formatPoints(stats.returned)} pkt`} />
      <Tile
        label="Największa wygrana"
        value={stats.biggest_win === null ? "–" : `${formatPoints(stats.biggest_win)} pkt`}
      />
      <Tile
        label="Najwyższy trafiony kurs"
        value={stats.best_odds_won === null ? "–" : formatOdds(stats.best_odds_won)}
      />
    </div>
  );
}
