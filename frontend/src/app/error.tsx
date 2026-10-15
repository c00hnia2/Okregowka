"use client";

export default function Error({ error, retry }: { error: Error & { digest?: string }; retry: () => void }) {
  return (
    <div className="mx-auto max-w-lg space-y-4 rounded-xl border border-red-900/60 bg-red-950/30 p-6 text-center">
      <h2 className="text-lg font-semibold text-white">Nie udało się pobrać danych</h2>
      <p className="text-sm text-slate-300">
        Sprawdź, czy działa baza (<code>docker compose up -d</code>) i backend (
        <code>python -m uvicorn app.main:app</code>).
      </p>
      {error.digest && <p className="text-xs text-slate-500">Kod błędu: {error.digest}</p>}
      <button
        onClick={() => retry()}
        className="rounded-lg bg-emerald-600 px-4 py-2 text-sm font-medium text-white hover:bg-emerald-500"
      >
        Spróbuj ponownie
      </button>
    </div>
  );
}
