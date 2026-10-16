"use client";

export default function Error({ error, retry }: { error: Error & { digest?: string }; retry: () => void }) {
  return (
    <div className="mx-auto max-w-lg space-y-4 rounded-xl border border-brand-200 bg-brand-50 p-6 text-center">
      <h2 className="text-lg font-semibold text-slate-900">Nie udało się pobrać danych</h2>
      <p className="text-sm text-slate-600">
        Sprawdź, czy działa baza (<code>docker compose up -d</code>) i backend (
        <code>python -m uvicorn app.main:app</code>).
      </p>
      {error.digest && <p className="text-xs text-slate-400">Kod błędu: {error.digest}</p>}
      <button
        onClick={() => retry()}
        className="rounded-lg bg-brand-500 px-4 py-2 text-sm font-medium text-white hover:bg-brand-600"
      >
        Spróbuj ponownie
      </button>
    </div>
  );
}
