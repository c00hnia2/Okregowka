import Link from "next/link";

export default function NotFound() {
  return (
    <div className="mx-auto max-w-lg space-y-4 py-12 text-center">
      <h2 className="text-2xl font-bold text-white">Nie znaleziono strony</h2>
      <p className="text-slate-400">Taki mecz lub strona nie istnieje.</p>
      <Link href="/" className="inline-block text-emerald-400 hover:text-emerald-300">
        Wróć do najbliższych meczów
      </Link>
    </div>
  );
}
