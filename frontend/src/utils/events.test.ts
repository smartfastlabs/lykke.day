import { describe, expect, it } from "vitest";
import type { Event } from "@/types/api";
import { isAllDayEvent, sortEvents } from "./events";

const event = (starts_at: string, ends_at?: string): Event =>
  ({ starts_at, ends_at }) as Event;

describe("isAllDayEvent", () => {
  it.each([
    ["2026-03-10T00:00:00", "2026-03-11T00:00:00", true],
    // The clocks go forward, so this day is an hour short.
    ["2026-03-08T00:00:00", "2026-03-09T00:00:00", true],
    ["2026-03-10T09:00:00", "2026-03-10T17:00:00", false],
    ["2026-03-10T09:00:00", undefined, false],
  ])("from %s to %s: %s", (start, end, expected) => {
    expect(isAllDayEvent(event(start, end))).toBe(expected);
  });
});

it("sorts events by when they start", () => {
  const early = event("2026-03-10T09:00:00Z");
  const late = event("2026-03-10T09:30:00-05:00");
  expect(sortEvents([late, early])).toEqual([early, late]);
});
