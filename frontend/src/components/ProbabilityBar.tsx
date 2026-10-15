import { formatPercent } from "@/lib/format";

type Props = { home: number; draw: number; away: number };

const SEGMENTS = [
  { key: "home", label: "1", color: "bg-emerald-500" },
  { key: "draw", label: "X", color: "bg-slate-400" },
  { key: "away", label: "2", color: "bg-sky-500" },
] as const;

export function ProbabilityBar(props: Props) {
  return (
    <div>
      <div className="flex h-2 overflow-hidden rounded-full bg-slate-800">
        {SEGMENTS.map((s) => (
          <div key={s.key} className={s.color} style={{ width: `${props[s.key] * 100}%` }} />
        ))}
      </div>
      <div className="mt-1 flex justify-between text-xs text-slate-400">
        {SEGMENTS.map((s) => (
          <span key={s.key}>
            {s.label} {formatPercent(props[s.key])}
          </span>
        ))}
      </div>
    </div>
  );
}
