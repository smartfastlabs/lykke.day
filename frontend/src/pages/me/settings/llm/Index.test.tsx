import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@solidjs/testing-library";
import type { JSX } from "solid-js";
import type { Settings } from "@/types/api/settings";

import LLMSettingsPage from "./Index";

const {
  updateSettingsMock,
  listBasePersonalitiesMock,
  getLLMSystemPromptPreviewMock,
  refetchMock,
} = vi.hoisted(() => ({
  updateSettingsMock: vi.fn(),
  listBasePersonalitiesMock: vi.fn(),
  getLLMSystemPromptPreviewMock: vi.fn(),
  refetchMock: vi.fn(),
}));

let settings: Settings | null = null;

vi.mock("@/providers/auth", () => ({
  useAuth: () => ({
    settings: () => settings,
    refetch: refetchMock,
  }),
}));

vi.mock("@/utils/api", () => ({
  authAPI: {
    getLLMSystemPromptPreview: getLLMSystemPromptPreviewMock,
  },
  settingsAPI: {
    update: updateSettingsMock,
  },
  basePersonalityAPI: {
    list: listBasePersonalitiesMock,
  },
}));

vi.mock("@/providers/notifications", () => ({
  globalNotifications: {
    addSuccess: vi.fn(),
    addError: vi.fn(),
  },
}));

vi.mock("@/components/shared/SettingsPage", () => ({
  default: (props: { children: JSX.Element }) => <div>{props.children}</div>,
}));

describe("LLMSettingsPage base personality select", () => {
  beforeEach(() => {
    updateSettingsMock.mockReset();
    listBasePersonalitiesMock.mockReset();
    getLLMSystemPromptPreviewMock.mockReset();
    refetchMock.mockReset();

    settings = {
      name: "Test",
      template_defaults: [],
      day_starts_at: "03:00:00",
      llm_provider: "anthropic",
      base_personality_slug: "custom-slug",
      llm_personality_amendments: [],
    calendar_entry_notification_settings: { enabled: true, rules: [] },
    };

    getLLMSystemPromptPreviewMock.mockResolvedValue({
      rendered_prompt: "",
    });
  });

  it("shows the persisted slug even when it is missing from fetched options", async () => {
    listBasePersonalitiesMock.mockResolvedValue([
      { slug: "default", label: "Default" },
    ]);

    const { container } = render(() => <LLMSettingsPage />);

    await waitFor(() => {
      const select = container.querySelector("#base-personality");
      expect(select).toBeTruthy();
      const selectedOption = container.querySelector(
        "#base-personality option:checked",
      );
      expect(selectedOption?.getAttribute("value")).toBe("custom-slug");
    });

    const fallbackOption = screen.getByRole("option", { name: "custom-slug" });
    expect(fallbackOption.getAttribute("value")).toBe("custom-slug");
  });

  it("does not duplicate the option when the persisted slug already exists", async () => {
    listBasePersonalitiesMock.mockResolvedValue([
      { slug: "default", label: "Default" },
      { slug: "custom-slug", label: "Custom Slug" },
    ]);

    const { container } = render(() => <LLMSettingsPage />);

    await waitFor(() => {
      const select = container.querySelector("#base-personality");
      expect(select).toBeTruthy();
      const selectedOption = container.querySelector(
        "#base-personality option:checked",
      );
      expect(selectedOption?.getAttribute("value")).toBe("custom-slug");
    });

    const options = container.querySelectorAll(
      '#base-personality option[value="custom-slug"]',
    );
    expect(options.length).toBe(1);
  });
});
