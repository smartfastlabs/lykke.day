import { useNavigate } from "@solidjs/router";
import { Component, Show, createResource, createSignal } from "solid-js";
import { faArrowRightFromBracket, faRotate } from "@fortawesome/free-solid-svg-icons";
import SettingsPage, { ActionButton } from "@/components/shared/SettingsPage";
import CalendarList from "@/components/calendars/List";
import { calendarAPI } from "@/utils/api";

const CalendarsPage: Component = () => {
  const navigate = useNavigate();
  const [calendars, { mutate }] = createResource(calendarAPI.getAll);
  const [isSyncing, setIsSyncing] = createSignal(false);

  const handleNavigate = (id?: string | null) => {
    if (!id) return;
    navigate(`/me/settings/calendars/${id}`);
  };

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

  const actionButtons = (): ActionButton[] => [
    {
      label: isSyncing() ? "Syncing..." : "Sync now",
      icon: faRotate,
      onClick: () => void handleSync(),
    },
    {
      label: "Connect Google Calendar",
      icon: faArrowRightFromBracket,
      onClick: () => {
        window.location.href = "/api/google/login";
      },
    },
  ];

  return (
    <SettingsPage heading="Calendars" actionButtons={actionButtons()}>
      <Show
        when={calendars()}
        fallback={<div class="text-center text-gray-500 py-8">Loading...</div>}
      >
        <CalendarList
          calendars={calendars()!}
          onItemClick={(calendar) => handleNavigate(calendar.id)}
        />
      </Show>
    </SettingsPage>
  );
};

export default CalendarsPage;

