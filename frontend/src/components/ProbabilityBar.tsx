import { formatPercent } from "@/lib/format";

type Props = { home: number; draw: number; away: number };

const SEGMENTS = [
  { key: "home", label: "Gospodarz", color: "bg-brand-500" },
  { key: "draw", label: "Remis", color: "bg-slate-300" },
  { key: "away", label: "Gość", color: "bg-amber-400" },
] as const;

export function ProbabilityBar(props: Props) {
  return (
    <div>
      <div className="flex h-2 overflow-hidden rounded-full bg-slate-100">
        {SEGMENTS.map((s) => (
          <div key={s.key} className={s.color} style={{ width: `${props[s.key] * 100}%` }} />
        ))}
      </div>
      <div className="mt-1.5 flex justify-between text-xs text-slate-500">
        {SEGMENTS.map((s) => (
          <span key={s.key} className="flex items-center gap-1.5">
            <span className={`h-2 w-2 rounded-full ${s.color}`} />
            {s.label}: <span className="font-semibold text-slate-700">{formatPercent(props[s.key])}</span>
          </span>
        ))}
      </div>
    </div>
  );
}
