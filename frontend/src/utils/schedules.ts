import type { RecurrenceSchedule, TaskFrequency } from "@/types/api";

/**
 * How often a routine can happen.
 *
 * Calendars have more: "once", and "weekly" or "bi-weekly" from a certain date. A routine
 * has no such date, so it would happen every day.
 */
export const ROUTINE_FREQUENCIES: TaskFrequency[] = [
  "DAILY",
  "WORK_DAYS",
  "WEEKENDS",
  "CUSTOM_WEEKLY",
  "MONTHLY",
  "YEARLY",
];

/** Say what is missing from a schedule, which would make it mean every day. */
export function getScheduleProblem(
  schedule: RecurrenceSchedule | null | undefined,
): string | null {
  if (schedule?.frequency === "CUSTOM_WEEKLY" && !schedule.weekdays?.length) {
    return "Select at least one day of the week";
  }
  if (schedule?.frequency === "MONTHLY" && !schedule.day_number) {
    return "Enter a day of the month";
  }
  if (schedule?.frequency === "YEARLY" && !schedule.day_number) {
    return "Enter a day of the year";
  }
  return null;
}
