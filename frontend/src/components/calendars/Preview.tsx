import { Component, Show } from "solid-js";
import type { CalendarWithCategory } from "./Form";
import GoogleCommand from "./GoogleCommand";
import { syncStatus } from "./syncStatus";

interface CalendarPreviewProps {
  calendar: CalendarWithCategory;
  isBusy: boolean;
  onToggleSync: () => void;
  onSync: (full: boolean) => void;
}

const BUTTON =
  "rounded-full border border-stone-200 bg-white px-5 py-3 text-sm font-semibold text-stone-600 shadow-sm transition hover:border-stone-300 hover:text-stone-800 disabled:cursor-not-allowed disabled:opacity-60";

const CalendarPreview: Component<CalendarPreviewProps> = (props) => {
  const status = () => syncStatus(props.calendar);

  return (
    <div class="rounded-xl border border-amber-100/80 bg-white/90 p-5 shadow-sm space-y-4">
      <div>
        <h2 class="text-lg font-semibold text-stone-800">Sync with Google</h2>
        <p
          class="text-sm"
          classList={{
            "text-stone-500": status().tone !== "problem",
            "text-rose-700": status().tone === "problem",
          }}
          role="status"
        >
          {props.isBusy ? "Syncing..." : status().text}
        </p>
      </div>

      <Show
        when={props.calendar.auth_token_id}
        fallback={
          <GoogleCommand does="To connect Google" command="lykke google connect" />
        }
      >
        <div class="flex flex-wrap gap-2">
          <button
            type="button"
            class={BUTTON}
            disabled={props.isBusy}
            onClick={() => props.onToggleSync()}
          >
            {props.calendar.sync_enabled ? "Turn off" : "Turn on"}
          </button>
          <Show when={props.calendar.sync_enabled}>
            <button
              type="button"
              class={BUTTON}
              disabled={props.isBusy}
              onClick={() => props.onSync(false)}
            >
              Sync now
            </button>
            <button
              type="button"
              class={BUTTON}
              disabled={props.isBusy}
              title="Reads the whole calendar instead of only what changed"
              onClick={() => props.onSync(true)}
            >
              Fetch everything again
            </button>
          </Show>
        </div>
      </Show>

      <Show when={props.calendar.sync_error === "RECONNECT"}>
        <GoogleCommand does="To reconnect" command="lykke google connect" />
      </Show>
    </div>
  );
};

export default CalendarPreview;
