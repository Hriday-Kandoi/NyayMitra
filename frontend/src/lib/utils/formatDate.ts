/**
 * Parse court dates, which arrive as "2026-12-08", "08-12-2026" or "08/12/2026".
 * `new Date("08-12-2026")` is invalid in browsers, so never pass these to Date directly.
 */
export function parseCourtDate(value?: string | null): Date | null {
  if (!value) return null;
  const iso = value.match(/^(\d{4})-(\d{2})-(\d{2})/);
  if (iso) return new Date(+iso[1], +iso[2] - 1, +iso[3]);
  const dmy = value.match(/^(\d{1,2})[-/](\d{1,2})[-/](\d{4})$/);
  if (dmy) return new Date(+dmy[3], +dmy[2] - 1, +dmy[1]);
  const d = new Date(value);
  return isNaN(d.getTime()) ? null : d;
}

/** "8 December 2026" style, or the fallback when the date is missing/unreadable. */
export function formatCourtDate(
  value?: string | null,
  fallback = "Not scheduled",
  month: "long" | "short" = "long"
): string {
  const d = parseCourtDate(value);
  return d ? d.toLocaleDateString("en-IN", { day: "numeric", month, year: "numeric" }) : fallback;
}

/** Whole days from today (local time) to the date; negative when in the past. */
export function daysFromToday(d: Date): number {
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const target = new Date(d);
  target.setHours(0, 0, 0, 0);
  return Math.round((target.getTime() - today.getTime()) / 86_400_000);
}
