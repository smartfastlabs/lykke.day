import { expect, it } from "vitest";
import type { RecurrenceSchedule } from "@/types/api";
import { getScheduleProblem } from "./schedules";

it.each<[RecurrenceSchedule | null, string | null]>([
  [null, null],
  [{ frequency: "DAILY" }, null],
  [{ frequency: "CUSTOM_WEEKLY" }, "Select at least one day of the week"],
  [
    { frequency: "CUSTOM_WEEKLY", weekdays: [] },
    "Select at least one day of the week",
  ],
  [{ frequency: "CUSTOM_WEEKLY", weekdays: [0] }, null],
  [{ frequency: "MONTHLY" }, "Enter a day of the month"],
  [{ frequency: "MONTHLY", day_number: 31 }, null],
  [{ frequency: "YEARLY", day_number: null }, "Enter a day of the year"],
])("%j: %s", (schedule, problem) => {
  expect(getScheduleProblem(schedule)).toBe(problem);
});
