import { useNavigate } from "@solidjs/router";
import { Component, Show, createResource, createSignal } from "solid-js";
import { faRotate } from "@fortawesome/free-solid-svg-icons";
import SettingsPage, { ActionButton } from "@/components/shared/SettingsPage";
import CalendarList from "@/components/calendars/List";
import GoogleCommand from "@/components/calendars/GoogleCommand";
import { calendarAPI } from "@/utils/api";

const CalendarsPage: Component = () => {
  const navigate = useNavigate();
  const [calendars, { mutate }] = createResource(calendarAPI.getAll);
  const [isSyncing, setIsSyncing] = createSignal(false);

  const handleNavigate = (id?: string | null) => {
    if (!id) return;
    navigate(`/me/settings/calendars/${id}`);
  };

  const isGoogleConnected = () =>
    calendars()?.some((c) => c.platform === "google" && c.auth_token_id);

  const handleSync = async () => {
    if (isSyncing()) return;
    setIsSyncing(true);
    try {
      mutate(await calendarAPI.syncAll());
    } catch {
      // The API layer already showed the error.
    } finally {
      setIsSyncing(false);
    }
  };

  const actionButtons = (): ActionButton[] =>
    isGoogleConnected()
      ? [
          {
            label: isSyncing() ? "Syncing..." : "Sync now",
            icon: faRotate,
            onClick: () => void handleSync(),
          },
        ]
      : [];

  return (
    <SettingsPage heading="Calendars" actionButtons={actionButtons()}>
      <Show
        when={calendars()}
        fallback={<div class="text-center text-gray-500 py-8">Loading...</div>}
      >
        <div class="space-y-4">
          <Show
            when={isGoogleConnected()}
            fallback={
              <GoogleCommand
                does="To see your Google calendars here"
                command="lykke google setup"
              />
            }
          >
            <Show when={calendars()!.some((c) => c.sync_error === "RECONNECT")}>
              <GoogleCommand does="To reconnect Google" command="lykke google connect" />
            </Show>
          </Show>
          <CalendarList
            calendars={calendars()!}
            onItemClick={(calendar) => handleNavigate(calendar.id)}
          />
        </div>
      </Show>
    </SettingsPage>
  );
};

export default CalendarsPage;

