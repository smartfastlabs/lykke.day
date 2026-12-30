import { describe, expect, it } from "vitest";

import { createId } from "@/utils/ids";

describe("createId", () => {
  it("makes different UUIDs, of version 4", () => {
    const ids = Array.from({ length: 100 }, createId);

    expect(new Set(ids).size).toBe(100);
    for (const id of ids) {
      expect(id).toMatch(
        /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/,
      );
    }
  });
});
