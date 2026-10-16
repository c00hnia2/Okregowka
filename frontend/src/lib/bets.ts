import type { BetLeg, BetStatus } from "@/lib/api";

export function legPickLabel(leg: BetLeg) {
  if (leg.market === "total_goals") {
    return `${leg.selection === "over" ? "Powyżej" : "Poniżej"} ${leg.line} goli`;
  }
  if (leg.selection === "home") return `${leg.match.home_team.name} (1)`;
  if (leg.selection === "away") return `${leg.match.away_team.name} (2)`;
  return "Remis (X)";
}

export const BET_STATUS: Record<BetStatus, { label: string; className: string }> = {
  open: { label: "W grze", className: "bg-brand-100 text-brand-700" },
  won: { label: "Wygrany", className: "bg-emerald-100 text-emerald-700" },
  lost: { label: "Przegrany", className: "bg-slate-100 text-slate-500" },
  refunded: { label: "Zwrot", className: "bg-amber-100 text-amber-700" },
};
