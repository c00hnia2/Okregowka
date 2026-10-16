import type { Metadata } from "next";
import { Suspense } from "react";

import { BlockSkeleton } from "@/components/Skeleton";
import { getModel } from "@/lib/api";
import { formatDateTime, formatPercent } from "@/lib/format";

export const metadata: Metadata = { title: "Model AI" };

const MODEL_NAMES: Record<string, string> = {
  dixon_coles: "Dixon-Coles (rozkład Poissona)",
  elo: "Ranking Elo",
  random_forest: "Random Forest",
  logistic_regression: "Regresja logistyczna",
  baseline: "Częstości historyczne",
};

export default function ModelPage() {
  return (
    <div className="space-y-6">
      <h1 className="text-3xl font-bold tracking-tight text-slate-900">Model AI</h1>
      <Suspense fallback={<BlockSkeleton />}>
        <ModelInfo />
      </Suspense>
      <HowItWorks />
    </div>
  );
}

async function ModelInfo() {
  const model = await getModel();
  if (!model) {
    return (
      <p className="rounded-xl border border-slate-200 bg-white shadow-sm p-6 text-slate-500">
        Model nie został jeszcze wytrenowany. Uruchom{" "}
        <code className="text-slate-800">python -m app.jobs sync</code>.
      </p>
    );
  }

  const m = model.metrics;
  const stats = [
    { label: "Trafione typy 1X2", value: m.accuracy !== undefined ? formatPercent(m.accuracy) : "–" },
    { label: "RPS (im mniej, tym lepiej)", value: m.rps?.toFixed(4) ?? "–" },
    { label: "Log loss", value: m.log_loss?.toFixed(4) ?? "–" },
    { label: "Mecze w treningu", value: String(model.n_matches) },
  ];

  return (
    <section className="space-y-4 rounded-xl border border-slate-200 bg-white shadow-sm p-6">
      <div>
        <h2 className="text-xl font-semibold text-slate-900">
          {MODEL_NAMES[model.model_name] ?? model.model_name}
        </h2>
        <p className="text-sm text-slate-500">
          Wersja {model.version} · wytrenowany {formatDateTime(model.trained_at)}
        </p>
      </div>
      <dl className="grid grid-cols-2 gap-3 md:grid-cols-4">
        {stats.map((s) => (
          <div key={s.label} className="rounded-lg bg-brand-50 p-3">
            <dt className="text-xs text-slate-500">{s.label}</dt>
            <dd className="mt-1 font-mono text-2xl text-slate-900">{s.value}</dd>
          </div>
        ))}
      </dl>
      {m.n_test !== undefined && (
        <p className="text-xs text-slate-500">
          Metryki z testu na {m.n_test} ostatnich meczach, których model nie widział podczas
          treningu. Dla porównania: losowe typowanie trafia ok. 33%, a stawianie zawsze na
          gospodarza – ok. 53% w tej lidze.
        </p>
      )}
    </section>
  );
}

function HowItWorks() {
  const steps = [
    {
      title: "Siła ataku i obrony",
      text: "Dla każdej drużyny model szacuje, ile goli zwykle strzela i ile traci, uwzględniając przewagę własnego boiska.",
    },
    {
      title: "Rozkład wyników",
      text: "Z tych sił wynika oczekiwana liczba goli (xG) obu drużyn, a rozkład Poissona zamienia ją na prawdopodobieństwo każdego wyniku: 0:0, 1:0, 2:1…",
    },
    {
      title: "Świeższe mecze ważą więcej",
      text: "Waga meczu spada o połowę mniej więcej co sezon, więc wyniki z bieżących rozgrywek liczą się bardziej niż te sprzed lat.",
    },
    {
      title: "Kursy sprawiedliwe",
      text: "Kurs to 1 / prawdopodobieństwo. Szansa 50% daje kurs 2.00 – bez marży, którą doliczają bukmacherzy.",
    },
  ];

  return (
    <section className="grid gap-4 md:grid-cols-2">
      {steps.map((s, i) => (
        <div key={s.title} className="rounded-xl border border-slate-200 bg-white shadow-sm p-5">
          <p className="text-xs font-semibold text-brand-500">Krok {i + 1}</p>
          <h3 className="mt-1 font-semibold text-slate-900">{s.title}</h3>
          <p className="mt-2 text-sm text-slate-500">{s.text}</p>
        </div>
      ))}
    </section>
  );
}
