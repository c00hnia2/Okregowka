import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import Link from "next/link";
import { Suspense } from "react";

import { BetSlip } from "@/components/BetSlip";
import { BetSlipLoader } from "@/components/BetSlipLoader";
import { Nav, NavLinks } from "@/components/Nav";
import { UserMenu, UserMenuSkeleton } from "@/components/UserMenu";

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
        <header className="border-b border-brand-100 bg-brand-50">
          <div className="mx-auto flex max-w-7xl flex-wrap items-center gap-x-6 gap-y-3 px-4 py-4">
            <Link href="/" className="text-lg font-bold tracking-tight text-slate-900">
              Okręgówka <span className="text-brand-500">AI</span>
            </Link>
            <div className="order-last w-full md:order-none md:w-auto md:flex-1">
              <Suspense fallback={<NavLinks pathname={null} />}>
                <Nav />
              </Suspense>
            </div>
            <div className="ml-auto">
              <Suspense fallback={<UserMenuSkeleton />}>
                <UserMenu />
              </Suspense>
            </div>
          </div>
        </header>

        <div className="mx-auto w-full max-w-7xl flex-1 gap-8 px-4 py-8 lg:grid lg:grid-cols-[minmax(0,1fr)_320px]">
          <main className="min-w-0">{children}</main>
          <Suspense fallback={<BetSlip balance={null} loading />}>
            <BetSlipLoader />
          </Suspense>
        </div>

        <footer className="border-t border-brand-100 bg-brand-50/60 py-6 pb-20 text-center text-xs text-slate-500 lg:pb-6">
          Symulator typowania na wirtualne punkty – bez prawdziwych pieniędzy. Kursy są
          „sprawiedliwe” (1 / prawdopodobieństwo), bez marży bukmachera.
        </footer>
      </body>
    </html>
  );
}
