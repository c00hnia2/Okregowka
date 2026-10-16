import Image from "next/image";

import { logoPath } from "@/lib/logos";

const SIZES = { sm: 20, md: 32, lg: 64 } as const;

const IGNORED_WORDS = new Set(["lks", "ks", "gks", "glks", "gts", "bap", "ii", "iii"]);

function initials(name: string) {
  const words = name.split(/[\s-]+/).filter((w) => !IGNORED_WORDS.has(w.toLowerCase()));
  return (words.length ? words : name.split(/\s+/))
    .slice(0, 2)
    .map((w) => w[0]?.toUpperCase())
    .join("");
}

type Props = { name: string; size?: keyof typeof SIZES };

export function TeamLogo({ name, size = "md" }: Props) {
  const px = SIZES[size];
  const src = logoPath(name);

  if (src) {
    return (
      <Image src={src} alt={`Herb: ${name}`} width={px} height={px} className="shrink-0 object-contain" />
    );
  }

  return (
    <span
      aria-hidden
      className="flex shrink-0 items-center justify-center rounded-full bg-brand-100 font-bold text-brand-600"
      style={{ width: px, height: px, fontSize: px * 0.38 }}
    >
      {initials(name)}
    </span>
  );
}
