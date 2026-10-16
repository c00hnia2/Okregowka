const TIME_ZONE = "Europe/Warsaw";

const dayFormat = new Intl.DateTimeFormat("pl-PL", {
  timeZone: TIME_ZONE,
  weekday: "long",
  day: "numeric",
  month: "long",
});

const timeFormat = new Intl.DateTimeFormat("pl-PL", {
  timeZone: TIME_ZONE,
  hour: "2-digit",
  minute: "2-digit",
});

const dateTimeFormat = new Intl.DateTimeFormat("pl-PL", {
  timeZone: TIME_ZONE,
  day: "numeric",
  month: "long",
  year: "numeric",
  hour: "2-digit",
  minute: "2-digit",
});

const shortDayFormat = new Intl.DateTimeFormat("pl-PL", {
  timeZone: TIME_ZONE,
  weekday: "short",
  day: "2-digit",
  month: "2-digit",
});

export function formatShortDay(iso: string) {
  const parts = Object.fromEntries(
    shortDayFormat.formatToParts(new Date(iso)).map((p) => [p.type, p.value]),
  );
  return `${parts.weekday} ${parts.day}/${parts.month}`;
}
export const formatDay = (iso: string) => dayFormat.format(new Date(iso));
export const formatTime = (iso: string) => timeFormat.format(new Date(iso));
export const formatDateTime = (iso: string) => dateTimeFormat.format(new Date(iso));

export const formatPercent = (p: number) => `${Math.round(p * 100)}%`;
export const formatSignedPercent = (p: number | null) => {
  if (p === null) return "–";
  const value = Math.round(p * 1000) / 10;
  return `${value > 0 ? "+" : value < 0 ? "−" : ""}${Math.abs(value).toLocaleString("pl-PL")}%`;
};
export const formatOdds = (odds: number | null) => (odds === null ? "–" : odds.toFixed(2));
const pointsFormat = new Intl.NumberFormat("pl-PL", {
  useGrouping: "always",
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});
export const formatPoints = (points: number) => pointsFormat.format(points);
export const formatSignedPoints = (points: number) =>
  `${points > 0 ? "+" : points < 0 ? "−" : ""}${pointsFormat.format(Math.abs(points))}`;
export function eventsLabel(n: number) {
  if (n === 1) return "1 zdarzenie";
  const lastTwo = n % 100;
  const last = n % 10;
  return last >= 2 && last <= 4 && (lastTwo < 12 || lastTwo > 14)
    ? `${n} zdarzenia`
    : `${n} zdarzeń`;
}

export const formatGoals = (xg: number | null) => (xg === null ? "–" : xg.toFixed(2));
