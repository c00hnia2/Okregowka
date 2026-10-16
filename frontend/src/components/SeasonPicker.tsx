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
              ? "border-brand-300 bg-brand-50 text-brand-600"
              : "border-slate-200 text-slate-600 hover:border-brand-200 hover:bg-brand-50/50"
          }`}
        >
          {season}
        </Link>
      ))}
    </div>
  );
}
