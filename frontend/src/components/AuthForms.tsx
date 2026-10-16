"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useActionState, type ComponentProps } from "react";

import { loginAction, registerAction, type AuthState } from "@/app/actions/auth";

function Field({ label, ...props }: { label: string } & ComponentProps<"input">) {
  return (
    <label className="block">
      <span className="text-sm font-medium text-slate-700">{label}</span>
      <input
        {...props}
        className="mt-1 block w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-slate-900 outline-none transition focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
      />
    </label>
  );
}

function FormShell({
  state,
  pending,
  submitLabel,
  children,
  footer,
  action,
}: {
  state: AuthState;
  pending: boolean;
  submitLabel: string;
  children: React.ReactNode;
  footer: React.ReactNode;
  action: (formData: FormData) => void;
}) {
  return (
    <form action={action} className="space-y-4 rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
      {children}
      {state.error && (
        <p role="alert" className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">
          {state.error}
        </p>
      )}
      <button
        type="submit"
        disabled={pending}
        className="w-full rounded-lg bg-brand-500 px-4 py-2.5 font-semibold text-white transition hover:bg-brand-600 disabled:opacity-60"
      >
        {pending ? "Chwileczkę…" : submitLabel}
      </button>
      <p className="text-center text-sm text-slate-500">{footer}</p>
    </form>
  );
}

export function LoginForm() {
  const next = useSearchParams().get("next") ?? "/";
  const [state, action, pending] = useActionState(loginAction, {});
  return (
    <FormShell
      state={state}
      pending={pending}
      action={action}
      submitLabel="Zaloguj się"
      footer={
        <>
          Nie masz konta?{" "}
          <Link href="/rejestracja" className="font-medium text-brand-600 hover:underline">
            Zarejestruj się
          </Link>
        </>
      }
    >
      <input type="hidden" name="next" value={next} />
      <Field
        label="Nazwa użytkownika lub e-mail"
        name="login"
        autoComplete="username"
        required
        defaultValue={state.values?.login}
      />
      <Field label="Hasło" name="password" type="password" autoComplete="current-password" required />
    </FormShell>
  );
}

export function RegisterForm() {
  const [state, action, pending] = useActionState(registerAction, {});
  return (
    <FormShell
      state={state}
      pending={pending}
      action={action}
      submitLabel="Załóż konto"
      footer={
        <>
          Masz już konto?{" "}
          <Link href="/logowanie" className="font-medium text-brand-600 hover:underline">
            Zaloguj się
          </Link>
        </>
      }
    >
      <Field
        label="Nazwa użytkownika"
        name="username"
        autoComplete="username"
        required
        minLength={3}
        maxLength={30}
        pattern="[A-Za-z0-9_.\-]{3,30}"
        title="3–30 znaków: litery, cyfry oraz _ . -"
        defaultValue={state.values?.username}
      />
      <Field
        label="E-mail"
        name="email"
        type="email"
        autoComplete="email"
        required
        defaultValue={state.values?.email}
      />
      <Field
        label="Hasło (min. 8 znaków)"
        name="password"
        type="password"
        autoComplete="new-password"
        required
        minLength={8}
      />
      <Field
        label="Powtórz hasło"
        name="password2"
        type="password"
        autoComplete="new-password"
        required
        minLength={8}
      />
    </FormShell>
  );
}
