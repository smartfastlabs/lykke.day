import { Component, For, createEffect, createMemo, createResource, createSignal } from "solid-js";
import { FormError, Input, Select, SubmitButton } from "@/components/forms";
import { dayTemplateAPI } from "@/utils/api";
import type { DayTemplate } from "@/types/api";
import type {
  Settings,
  SettingsUpdate,
} from "@/types/api/settings";

const WEEKDAY_LABELS = [
  "Monday",
  "Tuesday",
  "Wednesday",
  "Thursday",
  "Friday",
  "Saturday",
  "Sunday",
];

interface ProfileFormProps {
  initialData: Settings;
  onSubmit: (payload: SettingsUpdate) => Promise<void>;
  isLoading?: boolean;
  error?: string;
  onChange?: (payload: SettingsUpdate) => void;
  showSubmitButton?: boolean;
  formId?: string;
  submitText?: string;
  loadingText?: string;
}

const ProfileForm: Component<ProfileFormProps> = (props) => {
  const [dayTemplates] = createResource<DayTemplate[]>(dayTemplateAPI.getAll);
  const [name, setName] = createSignal(props.initialData.name ?? "");
  const [timezone, setTimezone] = createSignal(
    props.initialData.timezone ?? ""
  );
  const [dayStartsAt, setDayStartsAt] = createSignal(
    props.initialData.day_starts_at.slice(0, 5)
  );
  const [templateDefaults, setTemplateDefaults] = createSignal<string[]>(
    Array.from(
      { length: 7 },
      (_, idx) => props.initialData.template_defaults[idx] ?? "default"
    )
  );

  const templateOptions = createMemo<string[]>(() => {
    const baseOptions = ["default"];
    const templateSlugs =
      dayTemplates()
        ?.map((template) => template.slug)
        .filter(Boolean) ?? [];
    const existingValues = templateDefaults().filter(Boolean);

    return Array.from(new Set([...baseOptions, ...templateSlugs, ...existingValues]));
  });

  const updateTemplateDefault = (index: number, value: string) => {
    setTemplateDefaults((prev) => {
      const updated = [...prev];
      updated[index] = value;
      return updated;
    });
  };

  const buildPayload = (): SettingsUpdate => ({
    name: name().trim() || null,
    template_defaults: templateDefaults().map((value) => value.trim() || "default"),
    timezone: timezone().trim() || null,
    day_starts_at: dayStartsAt(),
  });

  createEffect(() => {
    props.onChange?.(buildPayload());
  });

  const handleSubmit = async (event: Event) => {
    event.preventDefault();
    await props.onSubmit(buildPayload());
  };

  const shouldShowSubmit = () => props.showSubmitButton ?? true;
  const submitText = () => props.submitText ?? "Update Profile";
  const loadingText = () => props.loadingText ?? "Updating...";

  return (
    <form id={props.formId} class="space-y-8" onSubmit={handleSubmit}>
      <div class="rounded-xl border border-amber-100/80 bg-white/90 p-6 shadow-sm space-y-4">
        <h2 class="text-lg font-semibold text-stone-800">Profile</h2>

        <div class="space-y-4">
          <div class="space-y-1">
            <label class="text-xs font-medium text-neutral-600" for="profile-name">
              What Lykke calls you
            </label>
            <Input
              id="profile-name"
              placeholder="Name"
              value={name}
              onChange={setName}
            />
          </div>

          <div class="space-y-1">
            <label class="text-xs font-medium text-neutral-600" for="profile-timezone">
              Timezone
            </label>
            <Input
              id="profile-timezone"
              placeholder="e.g. America/Chicago"
              value={timezone}
              onChange={setTimezone}
            />
          </div>

          <div class="space-y-1">
            <label class="text-xs font-medium text-neutral-600" for="profile-day-starts-at">
              A new day starts at
            </label>
            <Input
              id="profile-day-starts-at"
              type="time"
              placeholder="A new day starts at"
              value={dayStartsAt}
              onChange={setDayStartsAt}
              max="12:00"
              required
            />
            <p class="text-xs text-stone-500">
              Before this time it's still the day before, so staying up late
              doesn't start a new day.
            </p>
          </div>
        </div>
      </div>

      <div class="rounded-xl border border-amber-100/80 bg-white/90 p-6 shadow-sm space-y-4">
        <div>
          <h2 class="text-lg font-semibold text-stone-800">Template defaults</h2>
          <p class="text-sm text-stone-500">
            Pick which day template to apply by default for each weekday.
          </p>
        </div>

        <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <For each={WEEKDAY_LABELS}>
            {(label, index) => (
              <div class="space-y-1">
                <label class="text-xs font-medium text-neutral-600">{label}</label>
                <Select<string>
                  id={`template-default-${index()}`}
                  placeholder={`${label} template`}
                  value={() => templateDefaults()[index()] || "default"}
                  onChange={(value) => updateTemplateDefault(index(), value)}
                  options={templateOptions()}
                />
              </div>
            )}
          </For>
        </div>
      </div>

      <FormError error={props.error} />

      {shouldShowSubmit() && (
        <SubmitButton
          isLoading={props.isLoading}
          loadingText={loadingText()}
          text={submitText()}
        />
      )}
    </form>
  );
};

export default ProfileForm;

