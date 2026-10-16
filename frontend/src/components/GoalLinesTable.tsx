import type { GoalLine } from "@/lib/api";
import { formatOdds, formatPercent } from "@/lib/format";

type Side = "over" | "under";

type Props = {
  lines: GoalLine[];
  selected?: { line: number; side: Side } | null;
  onSelect?: (line: number, side: Side, odds: number) => void;
};

export function GoalLinesTable({ lines, selected, onSelect }: Props) {
  if (lines.length === 0) return null;

  function cell(gl: GoalLine, side: Side) {
    const odds = side === "over" ? gl.odds_over : gl.odds_under;
    const p = side === "over" ? gl.p_over : gl.p_under;
    const text = (
      <>
        {formatOdds(odds)} <span className="text-xs opacity-60">({formatPercent(p)})</span>
      </>
    );
    if (!onSelect || odds === null) return text;

    const isSelected = selected?.line === gl.line && selected.side === side;
    return (
      <button
        type="button"
        aria-pressed={isSelected}
        onClick={() => onSelect(gl.line, side, odds)}
        className={`rounded-md border px-2 py-1 transition ${
          isSelected
            ? "border-brand-500 bg-brand-500 text-white"
            : "border-brand-100 bg-brand-50 hover:border-brand-500"
        }`}
      >
        {text}
      </button>
    );
  }

  return (
    <table className="w-full text-sm">
      <thead className="text-xs text-slate-500">
        <tr>
          <th className="py-1 text-left font-normal">Linia goli</th>
          <th className="py-1 text-right font-normal">Over</th>
          <th className="py-1 text-right font-normal">Under</th>
        </tr>
      </thead>
      <tbody className="font-mono text-slate-900">
        {lines.map((gl) => (
          <tr key={gl.line} className="border-t border-slate-100">
            <td className="py-1.5 text-left font-sans text-slate-600">{gl.line}</td>
            <td className="py-1.5 text-right">{cell(gl, "over")}</td>
            <td className="py-1.5 text-right">{cell(gl, "under")}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
