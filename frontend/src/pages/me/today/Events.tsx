import { Component, createMemo, For, Show } from "solid-js";
import { useStreamingData } from "@/providers/streamingData";
import { usePageAnimation } from "@/utils/navigation";
import { EventItem } from "@/components/events/EventItem";
import type { Event } from "@/types/api";
import { isAllDayEvent, sortEvents } from "@/utils/events";

const EmptyState: Component = () => null;

export const TodaysEventsView: Component = () => {
  const { events, now } = useStreamingData();
  const mounted = usePageAnimation("today-events");

  const sections = createMemo(() => {
    const allEvents = sortEvents(events() ?? []);
    const timedEvents = allEvents.filter((event) => !isAllDayEvent(event));
    const hasStarted = (event: Event) => new Date(event.starts_at) < now();
    return [
      { title: "All day", events: allEvents.filter(isAllDayEvent) },
      {
        title: "Upcoming",
        events: timedEvents.filter((event) => !hasStarted(event)),
      },
      {
        title: "Earlier today",
        events: timedEvents.filter(hasStarted).reverse(),
        isPast: true,
      },
    ].filter((section) => section.events.length > 0);
  });

  const totalEvents = createMemo(() => (events() ?? []).length);

  return (
    <div class="w-full">
      {/* Summary section */}
      <div
        class="mb-8 md:mb-12 transition-all duration-1000 ease-out"
        style={{
          opacity: mounted() ? 1 : 0,
          transform: mounted() ? "translateY(0)" : "translateY(-20px)",
        }}
      >
        <Show when={totalEvents() > 0}>
          <p class="text-stone-600 text-lg">
            {totalEvents()} {totalEvents() === 1 ? "event" : "events"} today
          </p>
        </Show>
      </div>

      {/* Events list */}
      <Show when={totalEvents() > 0} fallback={<EmptyState />}>
        <div class="space-y-8">
          <For each={sections()}>
            {(section) => (
              <div
                class="transition-all duration-1000 delay-200 ease-out"
                style={{
                  opacity: mounted() ? 1 : 0,
                  transform: mounted() ? "translateY(0)" : "translateY(20px)",
                }}
              >
                <h2
                  class="text-xl font-semibold text-stone-800 mb-4 flex items-center gap-2"
                  classList={{ "opacity-60": section.isPast }}
                >
                  <span>{section.title}</span>
                  <span class="text-sm font-normal text-stone-500">
                    ({section.events.length})
                  </span>
                </h2>
                <div class="space-y-3" classList={{ "opacity-60": section.isPast }}>
                  <For each={section.events}>
                    {(event) => <EventItem event={event} />}
                  </For>
                </div>
              </div>
            )}
          </For>
        </div>
      </Show>
    </div>
  );
};

export default TodaysEventsView;
