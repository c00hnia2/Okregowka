import type { Metadata } from "next";
import { redirect } from "next/navigation";
import { Suspense } from "react";

import { BlockSkeleton } from "@/components/Skeleton";
import type { TransactionKind } from "@/lib/api";
import { formatDateTime, formatPoints, formatSignedPoints } from "@/lib/format";
import { getCurrentWallet } from "@/lib/session";

export const metadata: Metadata = { title: "Portfel" };

const KIND_LABELS: Record<TransactionKind, string> = {
  signup_bonus: "Bonus powitalny",
  bet_stake: "Postawiony zakład",
  bet_payout: "Wygrana",
  bet_refund: "Zwrot stawki",
  adjustment: "Korekta",
};

export default function WalletPage() {
  return (
    <div className="space-y-6">
      <h1 className="text-3xl font-bold tracking-tight text-slate-900">Portfel</h1>
      <Suspense fallback={<BlockSkeleton />}>
        <WalletView />
      </Suspense>
    </div>
  );
}

async function WalletView() {
  const wallet = await getCurrentWallet();
  if (!wallet) redirect("/logowanie?next=/portfel");

  return (
    <>
      <section className="rounded-xl border border-brand-100 bg-brand-50 p-6">
        <p className="text-sm text-slate-500">Saldo</p>
        <p className="mt-1 font-mono text-4xl font-bold text-brand-600">
          {formatPoints(wallet.balance)} <span className="text-xl font-semibold">pkt</span>
        </p>
      </section>

      <section className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
        <h2 className="border-b border-slate-200 px-5 py-3 font-semibold text-slate-900">
          Historia operacji
        </h2>
        {wallet.transactions.length === 0 ? (
          <p className="px-5 py-6 text-sm text-slate-500">Brak operacji.</p>
        ) : (
          <ul className="divide-y divide-slate-100">
            {wallet.transactions.map((t) => (
              <li key={t.id} className="flex items-center justify-between gap-4 px-5 py-3">
                <div>
                  <p className="font-medium text-slate-900">{KIND_LABELS[t.kind] ?? t.kind}</p>
                  <p className="text-xs text-slate-500">{formatDateTime(t.created_at)}</p>
                </div>
                <div className="text-right">
                  <p
                    className={`font-mono font-semibold ${
                      t.amount > 0 ? "text-emerald-600" : "text-slate-900"
                    }`}
                  >
                    {formatSignedPoints(t.amount)}
                  </p>
                  <p className="text-xs text-slate-500">saldo {formatPoints(t.balance_after)}</p>
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>
    </>
  );
}
