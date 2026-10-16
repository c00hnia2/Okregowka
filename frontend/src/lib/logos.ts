import "server-only";

import fs from "node:fs";
import path from "node:path";

const LOGOS_DIR = path.join(process.cwd(), "public", "logos");
const EXTENSIONS = [".svg", ".png", ".webp", ".jpg", ".jpeg"];

/** „LKS Wisła Wielka” → „lks-wisla-wielka” (nazwa pliku herbu bez rozszerzenia). */
export function teamSlug(name: string) {
  return name
    .toLowerCase()
    .replace(/ł/g, "l")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "");
}

const available = new Map<string, string>();
if (fs.existsSync(LOGOS_DIR)) {
  for (const file of fs.readdirSync(LOGOS_DIR)) {
    const ext = path.extname(file).toLowerCase();
    if (EXTENSIONS.includes(ext)) available.set(path.basename(file, path.extname(file)), file);
  }
}

export function logoPath(teamName: string): string | null {
  const file = available.get(teamSlug(teamName));
  return file ? `/logos/${file}` : null;
}
