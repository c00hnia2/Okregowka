export function CardsSkeleton({ count = 4 }: { count?: number }) {
  return (
    <div className="grid gap-4 md:grid-cols-2">
      {Array.from({ length: count }, (_, i) => (
        <div key={i} className="h-48 animate-pulse rounded-xl border border-slate-800 bg-slate-900" />
      ))}
    </div>
  );
}

export function BlockSkeleton({ height = "h-64" }: { height?: string }) {
  return <div className={`${height} animate-pulse rounded-xl border border-slate-800 bg-slate-900`} />;
}
