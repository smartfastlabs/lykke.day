import { describe, expect, it } from "vitest";
import type { Calendar } from "@/types/api";
import { syncStatus } from "./syncStatus";

const now = new Date("2026-01-01T12:00:00Z");
const status = (calendar: Partial<Calendar>) =>
  syncStatus({ sync_enabled: true, ...calendar } as Calendar, now).text;

describe("syncStatus", () => {
  it("says how fresh a calendar is", () => {
    expect(status({ sync_enabled: false })).toBe("Sync off");
    expect(status({})).toBe("Waiting for the first sync");
    expect(status({ last_sync_at: "2026-01-01T11:59:30Z" })).toBe("Synced just now");
    expect(status({ last_sync_at: "2026-01-01T11:57:00Z" })).toBe("Synced 3 min ago");
    expect(status({ last_sync_at: "2026-01-01T10:59:00Z" })).toBe("Synced 1 hour ago");
  });

  it("says what is wrong", () => {
    expect(status({ sync_error: "RECONNECT" })).toBe("Google needs reconnecting");
    expect(
      status({ sync_error: "FAILED", last_sync_at: "2026-01-01T11:40:00Z" }),
    ).toBe("Couldn't sync, trying again soon. Last synced 20 min ago.");
  });
});
