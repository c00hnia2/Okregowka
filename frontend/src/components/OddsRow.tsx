import type { BetSelection, Prediction } from "@/lib/api";
import { formatOdds, formatPercent } from "@/lib/format";

type Props = {
  prediction: Prediction;
  homeLabel: string;
  awayLabel: string;
  selected?: BetSelection | null;
  onSelect?: (selection: BetSelection, odds: number, label: string) => void;
};

export function OddsRow({ prediction, homeLabel, awayLabel, selected, onSelect }: Props) {
  const { p_home, p_draw, p_away, odds } = prediction;
  const best = Math.max(p_home, p_draw, p_away);
  const cells = [
    { key: "home", label: homeLabel, p: p_home, odds: odds.home },
    { key: "draw", label: "Remis", p: p_draw, odds: odds.draw },
    { key: "away", label: awayLabel, p: p_away, odds: odds.away },
  ] as const;

  return (
    <div className="grid grid-cols-3 gap-2 sm:gap-3">
      {cells.map((c) => {
        const favourite = c.p === best;
        const isSelected = selected === c.key;
        const tone = isSelected
          ? "border-brand-500 bg-brand-500 text-white"
          : favourite
            ? "border-brand-300 bg-brand-100 text-slate-900"
            : "border-brand-100 bg-brand-50 text-slate-900";
        const content = (
          <>
            <span className={`truncate text-xs ${isSelected ? "text-brand-50" : "text-slate-600"}`}>
              {c.label}
            </span>
            <span className="text-lg font-extrabold italic">{formatOdds(c.odds)}</span>
          </>
        );
        const box = `flex w-full items-center justify-between gap-2 rounded-lg border px-3 py-1 ${tone}`;

        return (
          <div key={c.key}>
            {onSelect && c.odds !== null ? (
              <button
                type="button"
                aria-pressed={isSelected}
                onClick={() => onSelect(c.key, c.odds!, c.label)}
                className={`${box} cursor-pointer transition hover:border-brand-500`}
              >
                {content}
              </button>
            ) : (
              <div className={box}>{content}</div>
            )}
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
