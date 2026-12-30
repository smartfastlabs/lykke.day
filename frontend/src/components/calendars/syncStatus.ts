import type { Calendar } from "@/types/api";
import { timeAgo } from "@/utils/timeAgo";

export const syncStatus = (
  calendar: Calendar,
  now = new Date(),
): { text: string; tone: "ok" | "off" | "problem" } => {
  const last = calendar.last_sync_at;
  if (!calendar.sync_enabled) return { text: "Sync off", tone: "off" };
  if (calendar.sync_error === "RECONNECT") {
    return { text: "Google needs reconnecting", tone: "problem" };
  }
  if (calendar.sync_error) {
    const since = last ? ` Last synced ${timeAgo(last, now)}.` : "";
    return { text: `Couldn't sync, trying again soon.${since}`, tone: "problem" };
  }
  if (!last) return { text: "Waiting for the first sync", tone: "ok" };
  return { text: `Synced ${timeAgo(last, now)}`, tone: "ok" };
};
