import type { AlarmPreset } from "./utils";

export type LLMProvider = "anthropic" | "openai";
export type CalendarEntryNotificationChannel = "PUSH" | "TEXT" | "KIOSK_ALARM";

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

export interface UserSettings {
  template_defaults: string[];
  llm_provider?: LLMProvider | null;
  timezone?: string | null;
  base_personality_slug?: string;
  llm_personality_amendments: string[];
  morning_overview_time?: string | null; // HH:MM[:SS] format in user's local timezone
  alarm_presets?: AlarmPreset[];
  calendar_entry_notification_settings?: CalendarEntryNotificationSettings;
  status_signals?: StatusSignal[];
}

export interface UserSettingsUpdate {
  template_defaults?: string[];
  llm_provider?: LLMProvider | null;
  timezone?: string | null;
  base_personality_slug?: string | null;
  llm_personality_amendments?: string[] | null;
  morning_overview_time?: string | null; // HH:MM[:SS] format in user's local timezone
  alarm_presets?: AlarmPreset[] | null;
  calendar_entry_notification_settings?:
    | CalendarEntryNotificationSettings
    | null;
  status_signals?: StatusSignal[] | null;
}

export interface CurrentUser {
  id: string;
  name?: string | null;
  settings: UserSettings;
  created_at: string;
  updated_at: string | null;
}

export interface UserProfileUpdate {
  name?: string | null;
  settings?: UserSettingsUpdate;
}

export interface BasePersonalityOption {
  slug: string;
  label: string;
}
