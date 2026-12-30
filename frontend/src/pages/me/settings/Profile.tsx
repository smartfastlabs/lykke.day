import { useNavigate } from "@solidjs/router";
import { Component, Show, createMemo, createSignal } from "solid-js";

import ProfileForm from "@/components/profile/Form";
import SettingsPage from "@/components/shared/SettingsPage";
import { useAuth } from "@/providers/auth";
import { settingsAPI } from "@/utils/api";
import type { SettingsUpdate } from "@/types/api/settings";

const ProfileSettingsPage: Component = () => {
  const navigate = useNavigate();
  const { settings, refetch } = useAuth();
  const [error, setError] = createSignal("");
  const [isLoading, setIsLoading] = createSignal(false);
  const [isDirty, setIsDirty] = createSignal(false);

  const serializeProfile = (profile: SettingsUpdate) =>
    JSON.stringify({
      name: profile.name ?? null,
      timezone: profile.timezone ?? null,
      day_starts_at: profile.day_starts_at?.slice(0, 5) ?? null,
      template_defaults: profile.template_defaults ?? [],
    });

  const initialSignature = createMemo(() => {
    const current = settings();
    return current ? serializeProfile(current) : null;
  });

  const handleFormChange = (payload: SettingsUpdate) => {
    const baseline = initialSignature();
    if (!baseline) return;
    setIsDirty(serializeProfile(payload) !== baseline);
  };

  const handleUpdate = async (payload: SettingsUpdate) => {
    setError("");
    setIsLoading(true);
    try {
      await settingsAPI.update(payload);
      await refetch();
      navigate("/me/settings");
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : "Failed to update profile";
      setError(message);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <Show
      when={settings()}
      fallback={<div class="text-center text-gray-500 py-8">Loading...</div>}
    >
      {(current) => (
        <SettingsPage
          heading="Edit Profile"
          bottomLink={{ label: "Back to Settings", url: "/me/settings" }}
        >
          <div class="space-y-6">
            <div class="rounded-xl border border-amber-100/80 bg-white/90 p-5 shadow-sm">
              <div class="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
                <div class="space-y-1">
                  <div class="text-xs uppercase tracking-wide text-stone-400">
                    Profile
                  </div>
                  <div class="text-lg font-semibold text-stone-800">
                    {current().name || "Your profile"}
                  </div>
                  <Show
                    when={isDirty()}
                    fallback={<div class="text-xs text-stone-400">All changes saved</div>}
                  >
                    <div class="inline-flex items-center gap-2 text-xs font-medium text-amber-700">
                      <span class="h-2 w-2 rounded-full bg-amber-500" />
                      Unsaved changes
                    </div>
                  </Show>
                </div>
                <div class="flex flex-col gap-2 sm:flex-row sm:items-center">
                  <button
                    type="submit"
                    form="profile-form"
                    disabled={isLoading()}
                    class="w-full sm:w-auto rounded-full bg-stone-900 px-6 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-stone-800 disabled:cursor-not-allowed disabled:opacity-60"
                  >
                    {isLoading() ? "Saving..." : "Save changes"}
                  </button>
                </div>
              </div>
            </div>

            <ProfileForm
              formId="profile-form"
              initialData={current()}
              onSubmit={handleUpdate}
              onChange={handleFormChange}
              isLoading={isLoading()}
              error={error()}
              showSubmitButton={false}
            />
          </div>
        </SettingsPage>
      )}
    </Show>
  );
};

export default ProfileSettingsPage;

