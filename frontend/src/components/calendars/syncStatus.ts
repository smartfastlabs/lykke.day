import type { Calendar } from "@/types/api";

const timeAgo = (value: string, now: Date): string => {
  const minutes = Math.floor((now.getTime() - new Date(value).getTime()) / 60_000);
  if (minutes < 1) return "just now";
  if (minutes < 60) return `${minutes} min ago`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `${hours} ${hours === 1 ? "hour" : "hours"} ago`;
  return new Date(value).toLocaleDateString();
};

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
