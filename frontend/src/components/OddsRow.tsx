import type { Prediction } from "@/lib/api";
import { formatOdds, formatPercent } from "@/lib/format";

type Props = { prediction: Prediction; homeLabel: string; awayLabel: string };

export function OddsRow({ prediction, homeLabel, awayLabel }: Props) {
  const { p_home, p_draw, p_away, odds } = prediction;
  const best = Math.max(p_home, p_draw, p_away);
  const cells = [
    { key: "1", label: homeLabel, p: p_home, odds: odds.home },
    { key: "X", label: "Remis", p: p_draw, odds: odds.draw },
    { key: "2", label: awayLabel, p: p_away, odds: odds.away },
  ];

  return (
    <div className="grid grid-cols-3 gap-2 sm:gap-3">
      {cells.map((c) => {
        const favourite = c.p === best;
        return (
          <div key={c.key}>
            <div
              className={`flex items-center justify-between gap-2 rounded-lg border px-3 py-1 ${
                favourite ? "border-brand-300 bg-brand-100" : "border-brand-100 bg-brand-50"
              }`}
            >
              <span className="truncate text-xs text-slate-600">{c.label}</span>
              <span className="text-lg font-extrabold italic text-slate-900">
                {formatOdds(c.odds)}
              </span>
            </div>
            <div className="mx-1 mt-1 flex items-center gap-2">
              <div className="h-1 flex-1 overflow-hidden rounded-full bg-slate-100">
                <div
                  className={`h-full rounded-full ${favourite ? "bg-brand-500" : "bg-slate-300"}`}
                  style={{ width: `${c.p * 100}%` }}
                />
              </div>
              <span className="text-[11px] font-semibold text-slate-600">{formatPercent(c.p)}</span>
            </div>
          </div>
        );
      })}
    </div>
  );
}
