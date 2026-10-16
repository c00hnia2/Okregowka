import type { Metadata } from "next";
import { Suspense } from "react";

import { LoginForm } from "@/components/AuthForms";
import { BlockSkeleton } from "@/components/Skeleton";

export const metadata: Metadata = { title: "Logowanie" };

export default function LoginPage() {
  return (
    <div className="mx-auto max-w-sm space-y-6">
      <h1 className="text-3xl font-bold tracking-tight text-slate-900">Logowanie</h1>
      <Suspense fallback={<BlockSkeleton />}>
        <LoginForm />
      </Suspense>
    </div>
  );
}
