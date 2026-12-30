import type { AlarmPreset } from "./utils";

export type LLMProvider = "anthropic" | "openai";
export type CalendarEntryNotificationChannel = "PUSH" | "KIOSK_ALARM";

export interface CalendarEntryNotificationRule {
  channel: CalendarEntryNotificationChannel;
  minutes_before: number;
}

export interface CalendarEntryNotificationSettings {
  enabled: boolean;
  rules: CalendarEntryNotificationRule[];
}

export interface StatusSignalGoal {
  text: string;
  value?: number | null;
}

export interface StatusSignal {
  name: string;
  slug: string;
  description: string;
  goal: StatusSignalGoal;
}

export interface Settings {
  name?: string | null;
  template_defaults: string[];
  llm_provider?: LLMProvider | null;
  timezone?: string | null;
  day_starts_at: string; // HH:MM[:SS] format in local time
  base_personality_slug?: string;
  llm_personality_amendments: string[];
  morning_overview_time?: string | null; // HH:MM[:SS] format in local time
  alarm_presets?: AlarmPreset[];
  calendar_entry_notification_settings?: CalendarEntryNotificationSettings;
  status_signals?: StatusSignal[];
}

export interface SettingsUpdate {
  name?: string | null;
  template_defaults?: string[];
  llm_provider?: LLMProvider | null;
  timezone?: string | null;
  day_starts_at?: string; // HH:MM[:SS] format in local time
  base_personality_slug?: string | null;
  llm_personality_amendments?: string[] | null;
  morning_overview_time?: string | null; // HH:MM[:SS] format in local time
  alarm_presets?: AlarmPreset[] | null;
  calendar_entry_notification_settings?:
    | CalendarEntryNotificationSettings
    | null;
  status_signals?: StatusSignal[] | null;
}

export interface BasePersonalityOption {
  slug: string;
  label: string;
}
