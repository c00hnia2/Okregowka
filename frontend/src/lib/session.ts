import "server-only";

import { cookies } from "next/headers";

import { getMe, getMyBets, getMyStats, getWallet } from "@/lib/api";

const COOKIE_NAME = "okregowka_session";

export async function getToken() {
  return (await cookies()).get(COOKIE_NAME)?.value;
}

/** Ustawia ciasteczko sesji – wolno wołać tylko z Server Action. */
export async function setSession(token: string, maxAge: number) {
  (await cookies()).set(COOKIE_NAME, token, {
    httpOnly: true,
    secure: process.env.NODE_ENV === "production",
    sameSite: "lax",
    path: "/",
    maxAge,
  });
}

export async function clearSession() {
  (await cookies()).delete(COOKIE_NAME);
}

export async function getCurrentUser() {
  return getMe(await getToken());
}

export async function getCurrentWallet() {
  return getWallet(await getToken());
}

export async function getCurrentBets(settled?: boolean) {
  return getMyBets(await getToken(), settled);
}

export async function getCurrentStats() {
  return getMyStats(await getToken());
}

/** Przyjmuje tylko ścieżki w obrębie aplikacji, żeby `?next=` nie przekierował na obcą stronę. */
export function safeRedirectPath(value: FormDataEntryValue | string | null | undefined) {
  return typeof value === "string" && /^\/(?![/\\])/.test(value) ? value : "/";
}
