import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import Link from "next/link";
import { Suspense } from "react";

import { Nav, NavLinks } from "@/components/Nav";

import "./globals.css";

const geistSans = Geist({ variable: "--font-geist-sans", subsets: ["latin", "latin-ext"] });
const geistMono = Geist_Mono({ variable: "--font-geist-mono", subsets: ["latin"] });

export const metadata: Metadata = {
  title: { default: "Okręgówka AI", template: "%s · Okręgówka AI" },
  description: "Predykcje meczów ligi okręgowej oparte na modelu Dixona-Colesa.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="pl" className={`${geistSans.variable} ${geistMono.variable} h-full antialiased`}>
      <body className="flex min-h-full flex-col font-sans">
        <header className="border-b border-slate-800 bg-slate-950/80 backdrop-blur">
          <div className="mx-auto flex max-w-5xl flex-col gap-3 px-4 py-4 sm:flex-row sm:items-center sm:justify-between">
            <Link href="/" className="text-lg font-bold tracking-tight text-white">
              Okręgówka <span className="text-emerald-400">AI</span>
            </Link>
            <Suspense fallback={<NavLinks pathname={null} />}>
              <Nav />
            </Suspense>
          </div>
        </header>

        <main className="mx-auto w-full max-w-5xl flex-1 px-4 py-8">{children}</main>

        <footer className="border-t border-slate-800 py-6 text-center text-xs text-slate-500">
          Symulator typowania na wirtualne punkty – bez prawdziwych pieniędzy. Kursy są
          „sprawiedliwe” (1 / prawdopodobieństwo), bez marży bukmachera.
        </footer>
      </body>
    </html>
  );
}
