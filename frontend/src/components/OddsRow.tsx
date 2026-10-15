import type { Prediction } from "@/lib/api";
import { formatOdds } from "@/lib/format";

export function OddsRow({ prediction }: { prediction: Prediction }) {
  const { p_home, p_draw, p_away, odds } = prediction;
  const best = Math.max(p_home, p_draw, p_away);
  const cells = [
    { label: "1", p: p_home, odds: odds.home },
    { label: "X", p: p_draw, odds: odds.draw },
    { label: "2", p: p_away, odds: odds.away },
  ];

  return (
    <div className="grid grid-cols-3 gap-2">
      {cells.map((c) => (
        <div
          key={c.label}
          className={`rounded-lg border px-3 py-2 text-center ${
            c.p === best
              ? "border-emerald-500/60 bg-emerald-500/10"
              : "border-slate-700 bg-slate-800/60"
          }`}
        >
          <div className="text-xs text-slate-400">{c.label}</div>
          <div className="font-mono text-lg font-semibold text-slate-100">{formatOdds(c.odds)}</div>
        </div>
      ))}
    </div>
  );
}
