import { differenceInCalendarDays, format, parseISO } from "date-fns";

export function formatDate(dateStr) {
  if (!dateStr) return "—";
  return format(parseISO(dateStr), "d MMM yyyy");
}

export function daysUntil(dateStr) {
  if (!dateStr) return null;
  return differenceInCalendarDays(parseISO(dateStr), new Date());
}

export function urgencyClass(days) {
  if (days === null) return "";
  if (days < 0) return "urgency-overdue";
  if (days < 30) return "urgency-danger";
  if (days <= 60) return "urgency-warning";
  return "urgency-safe";
}

export function daysUntilLabel(days) {
  if (days === null) return "";
  if (days < 0) return `${Math.abs(days)} day${Math.abs(days) === 1 ? "" : "s"} overdue`;
  if (days === 0) return "Today";
  return `${days} day${days === 1 ? "" : "s"} remaining`;
}
