import { describe, expect, it } from "vitest";
import { DayClock, addDays } from "./dates";

const clock = new DayClock("03:00");

describe("DayClock", () => {
  it.each([
    ["2025-11-27T23:59", "2025-11-27"],
    ["2025-11-28T00:00", "2025-11-27"],
    ["2025-11-28T02:59", "2025-11-27"],
    ["2025-11-28T03:00", "2025-11-28"],
    ["2026-01-01T01:00", "2025-12-31"],
  ])("puts %s on %s", (moment, expected) => {
    expect(clock.dateOf(new Date(moment))).toBe(expected);
  });

  it("follows the setting", () => {
    const late = new Date("2025-11-28T01:00");
    expect(new DayClock("00:00").today(late)).toBe("2025-11-28");
    expect(new DayClock("01:30:00").today(late)).toBe("2025-11-27");
    expect(clock.tomorrow(late)).toBe("2025-11-28");
  });

  it.each([
    ["03:00", "2025-11-27T03:00"],
    ["23:00:00", "2025-11-27T23:00"],
    ["01:15", "2025-11-28T01:15"],
  ])("finds when %s comes by", (time, expected) => {
    expect(clock.at("2025-11-27", time)).toEqual(new Date(expected));
  });

  it("orders the small hours last", () => {
    const times = ["01:00", "23:00", "03:00", "12:00"];
    expect(
      times.sort((a, b) => clock.minutesInto(a) - clock.minutesInto(b)),
    ).toEqual(["03:00", "12:00", "23:00", "01:00"]);
  });
});

it("adds days across months", () => {
  expect(addDays("2025-11-30", 1)).toBe("2025-12-01");
  expect(addDays("2026-01-01", -1)).toBe("2025-12-31");
});
