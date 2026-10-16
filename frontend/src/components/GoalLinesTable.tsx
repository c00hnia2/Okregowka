import type { GoalLine } from "@/lib/api";
import { formatOdds, formatPercent } from "@/lib/format";

export function GoalLinesTable({ lines }: { lines: GoalLine[] }) {
  if (lines.length === 0) return null;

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
            <td className="py-1.5 text-right">
              {formatOdds(gl.odds_over)}{" "}
              <span className="text-xs text-slate-400">({formatPercent(gl.p_over)})</span>
            </td>
            <td className="py-1.5 text-right">
              {formatOdds(gl.odds_under)}{" "}
              <span className="text-xs text-slate-400">({formatPercent(gl.p_under)})</span>
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
