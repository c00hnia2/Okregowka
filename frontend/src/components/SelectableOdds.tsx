"use client";

import { GoalLinesTable } from "@/components/GoalLinesTable";
import { OddsRow } from "@/components/OddsRow";
import type { BetSelection, GoalLine, Prediction } from "@/lib/api";
import { pickKey, togglePick, useBetSlip } from "@/lib/slip";

type MatchInfo = { id: number; homeLabel: string; awayLabel: string };

function useMatchPicks(matchId: number) {
  return useBetSlip().picks.filter((p) => p.matchId === matchId);
}

export function SelectableOdds({ match, prediction }: { match: MatchInfo; prediction: Prediction }) {
  const picked = useMatchPicks(match.id).find((p) => p.market === "1x2");

  function select(selection: BetSelection, odds: number, label: string) {
    togglePick({
      key: pickKey(match.id, "1x2", selection, null),
      matchId: match.id,
      matchLabel: `${match.homeLabel} – ${match.awayLabel}`,
      market: "1x2",
      selection,
      line: null,
      odds,
      label,
      marketLabel: "Wynik meczu",
    });
  }

  return (
    <OddsRow
      prediction={prediction}
      homeLabel={match.homeLabel}
      awayLabel={match.awayLabel}
      selected={picked?.selection ?? null}
      onSelect={select}
    />
  );
}

export function SelectableGoalLines({ match, lines }: { match: MatchInfo; lines: GoalLine[] }) {
  const picked = useMatchPicks(match.id).find((p) => p.market === "total_goals");

  return (
    <GoalLinesTable
      lines={lines}
      selected={
        picked && picked.line !== null
          ? { line: picked.line, side: picked.selection as "over" | "under" }
          : null
      }
      onSelect={(line, side, odds) =>
        togglePick({
          key: pickKey(match.id, "total_goals", side, line),
          matchId: match.id,
          matchLabel: `${match.homeLabel} – ${match.awayLabel}`,
          market: "total_goals",
          selection: side,
          line,
          odds,
          label: `${side === "over" ? "Powyżej" : "Poniżej"} ${line} goli`,
          marketLabel: "Liczba goli",
        })
      }
    />
  );
}
