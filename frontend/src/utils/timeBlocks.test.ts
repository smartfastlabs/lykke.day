import { describe, expect, it } from "vitest";
import type { DayTemplate } from "@/types/api";
import { DayClock } from "./dates";
import { findTimeBlocks } from "./timeBlocks";

type TimeBlock = NonNullable<DayTemplate["time_blocks"]>[number];

const block = (name: string, start_time: string, end_time: string) =>
  ({ name, start_time, end_time }) as TimeBlock;
const blocks = [
  block("Wind down", "22:00:00", "01:00:00"),
  block("Work", "09:00:00", "17:00:00"),
];

describe("findTimeBlocks", () => {
  it.each([
    ["2025-11-27T08:00", null, "Work"],
    ["2025-11-27T09:00", "Work", "Wind down"],
    ["2025-11-27T17:00", null, "Wind down"],
    ["2025-11-27T23:00", "Wind down", null],
    ["2025-11-28T00:30", "Wind down", null],
    ["2025-11-28T01:00", null, null],
  ])("at %s is in %s before %s", (now, current, next) => {
    const found = findTimeBlocks(
      blocks,
      "2025-11-27",
      new Date(now),
      new DayClock(),
    );
    expect(found.current?.name ?? null).toBe(current);
    expect(found.next?.name ?? null).toBe(next);
  });

  it("starts with the first one on another day", () => {
    const found = findTimeBlocks(
      blocks,
      "2025-11-28",
      new Date("2025-11-27T12:00"),
      new DayClock(),
    );
    expect(found).toEqual({ current: null, next: blocks[1] });
  });
});
