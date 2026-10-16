import Link from "next/link";

import { logoutAction } from "@/app/actions/auth";
import { formatPoints } from "@/lib/format";
import { getCurrentUser } from "@/lib/session";

export async function UserMenu() {
  // Nagłówek jest w layoucie, ponad error.tsx – awaria API nie może tu wywrócić całej strony.
  const user = await getCurrentUser().catch(() => null);

  if (!user) {
    return (
      <div className="flex items-center gap-2 text-sm">
        <Link
          href="/logowanie"
          className="rounded-lg px-3 py-2 text-slate-600 transition hover:bg-brand-100 hover:text-slate-900"
        >
          Zaloguj
        </Link>
        <Link
          href="/rejestracja"
          className="rounded-lg bg-brand-500 px-3 py-2 font-medium text-white transition hover:bg-brand-600"
        >
          Załóż konto
        </Link>
      </div>
    );
  }

  return (
    <div className="flex items-center gap-2 text-sm">
      <Link
        href="/zaklady"
        className="rounded-lg px-3 py-2 text-slate-600 transition hover:bg-brand-100 hover:text-slate-900"
      >
        Moje zakłady
      </Link>
      <Link
        href="/portfel"
        title="Twój portfel"
        className="flex items-center gap-2 rounded-lg bg-white px-3 py-1.5 shadow-sm transition hover:ring-2 hover:ring-brand-200"
      >
        <span className="text-slate-600">{user.username}</span>
        <span className="font-mono font-semibold text-brand-600">{formatPoints(user.balance)} pkt</span>
      </Link>
      <form action={logoutAction}>
        <button
          type="submit"
          className="rounded-lg px-3 py-2 text-slate-500 transition hover:bg-brand-100 hover:text-slate-900"
        >
          Wyloguj
        </button>
      </form>
    </div>
  );
}

export function UserMenuSkeleton() {
  return <div className="h-9 w-40 animate-pulse rounded-lg bg-brand-100" />;
}
