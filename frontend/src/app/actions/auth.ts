"use server";

import { redirect } from "next/navigation";

import { ApiError, login, register, type Token } from "@/lib/api";
import { clearSession, safeRedirectPath, setSession } from "@/lib/session";

export type AuthState = {
  error?: string;
  values?: Record<string, string>;
};

const USERNAME_RE = /^[A-Za-z0-9_.-]{3,30}$/;

function field(formData: FormData, name: string) {
  const value = formData.get(name);
  return typeof value === "string" ? value.trim() : "";
}

async function startSession(call: () => Promise<Token>, values: Record<string, string>) {
  try {
    const token = await call();
    await setSession(token.access_token, token.expires_in);
  } catch (error) {
    if (error instanceof ApiError && error.status < 500) {
      return { error: error.status === 422 ? "Sprawdź poprawność danych" : error.message, values };
    }
    return { error: error instanceof Error ? error.message : "Nieznany błąd", values };
  }
  return null;
}

export async function loginAction(_prev: AuthState, formData: FormData): Promise<AuthState> {
  const values = { login: field(formData, "login") };
  const password = String(formData.get("password") ?? "");
  if (!values.login || !password) return { error: "Podaj login i hasło", values };

  const failed = await startSession(() => login({ login: values.login, password }), values);
  if (failed) return failed;
  redirect(safeRedirectPath(formData.get("next")));
}

export async function registerAction(_prev: AuthState, formData: FormData): Promise<AuthState> {
  const values = { username: field(formData, "username"), email: field(formData, "email") };
  const password = String(formData.get("password") ?? "");

  if (!USERNAME_RE.test(values.username)) {
    return {
      error: "Nazwa użytkownika: 3–30 znaków, tylko litery, cyfry oraz _ . -",
      values,
    };
  }
  if (!values.email.includes("@")) return { error: "Podaj poprawny adres e-mail", values };
  if (password.length < 8) return { error: "Hasło musi mieć co najmniej 8 znaków", values };
  if (password !== formData.get("password2")) return { error: "Hasła nie są takie same", values };

  const failed = await startSession(() => register({ ...values, password }), values);
  if (failed) return failed;
  redirect("/portfel");
}

export async function logoutAction() {
  await clearSession();
  redirect("/");
}
