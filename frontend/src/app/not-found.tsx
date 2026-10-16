import Link from "next/link";

export default function NotFound() {
  return (
    <div className="mx-auto max-w-lg space-y-4 py-12 text-center">
      <h2 className="text-2xl font-bold text-slate-900">Nie znaleziono strony</h2>
      <p className="text-slate-500">Taki mecz lub strona nie istnieje.</p>
      <Link href="/" className="inline-block text-brand-500 hover:text-brand-600">
        Wróć do najbliższych meczów
      </Link>
    </div>
  );
}
