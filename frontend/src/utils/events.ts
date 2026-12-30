import type { Event } from "@/types/api";

/** Whether an event takes all day, instead of starting at a certain time. */
export const isAllDayEvent = (event: Event): boolean => {
  const start = new Date(event.starts_at);
  const end = event.ends_at ? new Date(event.ends_at) : null;
  if (!end) return false;
  const diffHours = (end.getTime() - start.getTime()) / (1000 * 60 * 60);
  return diffHours >= 23;
};

/** Sort events by when they start. */
export const sortEvents = (events: Event[]): Event[] =>
  [...events].sort(
    (a, b) => new Date(a.starts_at).getTime() - new Date(b.starts_at).getTime(),
  );
