export function CardsSkeleton({ count = 4 }: { count?: number }) {
  return (
    <div className="space-y-3">
      {Array.from({ length: count }, (_, i) => (
        <div key={i} className="h-40 animate-pulse rounded-2xl border border-slate-200 bg-slate-50" />
      ))}
    </div>
  );
}

export function BlockSkeleton({ height = "h-64" }: { height?: string }) {
  return <div className={`${height} animate-pulse rounded-xl border border-slate-200 bg-slate-50`} />;
}
