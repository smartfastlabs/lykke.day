import { Component, Show } from "solid-js";
import { Calendar } from "@/types/api";
import { syncStatus } from "./syncStatus";

interface CalendarListItemProps {
  calendar: Calendar;
}

const CalendarListItem: Component<CalendarListItemProps> = (props) => {
  const status = () => syncStatus(props.calendar);

  return (
    <div class="flex items-center gap-4">
      <span class="flex-1 min-w-0 text-sm font-semibold text-stone-700 truncate">
        {props.calendar.name}
      </span>
      {/* Lykke's own calendar has nothing to sync with. */}
      <Show when={props.calendar.platform !== "lykke"}>
        <span
          class="text-[11px] px-2 py-1 rounded-full border"
          classList={{
            "bg-emerald-50 text-emerald-700 border-emerald-100": status().tone === "ok",
            "bg-stone-100 text-stone-500 border-stone-200": status().tone === "off",
            "bg-rose-50 text-rose-700 border-rose-100": status().tone === "problem",
          }}
        >
          {status().text}
        </span>
      </Show>
    </div>
  );
};

export default CalendarListItem;
