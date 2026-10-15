"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const LINKS = [
  { href: "/", label: "Najbliższe mecze" },
  { href: "/wyniki", label: "Wyniki" },
  { href: "/tabela", label: "Tabela" },
  { href: "/model", label: "Model AI" },
];

function isActive(href: string, pathname: string | null) {
  if (pathname === null) return false;
  return href === "/" ? pathname === "/" || pathname.startsWith("/mecze") : pathname.startsWith(href);
}

export function NavLinks({ pathname }: { pathname: string | null }) {
  return (
    <nav className="flex gap-1 overflow-x-auto">
      {LINKS.map((link) => (
        <Link
          key={link.href}
          href={link.href}
          className={`whitespace-nowrap rounded-lg px-3 py-2 text-sm transition ${
            isActive(link.href, pathname)
              ? "bg-emerald-500/15 text-emerald-300"
              : "text-slate-300 hover:bg-slate-800 hover:text-white"
          }`}
        >
          {link.label}
        </Link>
      ))}
    </nav>
  );
}

export function Nav() {
  return <NavLinks pathname={usePathname()} />;
}
