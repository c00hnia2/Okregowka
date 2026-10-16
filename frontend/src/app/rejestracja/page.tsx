import type { Metadata } from "next";

import { RegisterForm } from "@/components/AuthForms";

export const metadata: Metadata = { title: "Rejestracja" };

export default function RegisterPage() {
  return (
    <div className="mx-auto max-w-sm space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight text-slate-900">Załóż konto</h1>
        <p className="mt-2 text-sm text-slate-500">
          Na start dostajesz <strong className="text-brand-600">1000 wirtualnych punktów</strong> do
          typowania meczów. To tylko gra – punkty nie mają wartości pieniężnej.
        </p>
      </div>
      <RegisterForm />
    </div>
  );
}
