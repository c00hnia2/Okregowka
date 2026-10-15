import Link from "next/link";

type Props = { seasons: string[]; current: string; basePath: string };

export function SeasonPicker({ seasons, current, basePath }: Props) {
  return (
    <div className="flex flex-wrap gap-2">
      {seasons.map((season) => (
        <Link
          key={season}
          href={`${basePath}?sezon=${encodeURIComponent(season)}`}
          className={`rounded-full border px-3 py-1 text-sm transition ${
            season === current
              ? "border-emerald-500 bg-emerald-500/15 text-emerald-300"
              : "border-slate-700 text-slate-300 hover:border-slate-500"
          }`}
        >
          {season}
        </Link>
      ))}
    </div>
  );
}
