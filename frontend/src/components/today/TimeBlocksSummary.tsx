import {
  Component,
  Show,
  createMemo,
  createSignal,
  onCleanup,
  onMount,
} from "solid-js";
import { DayTemplate } from "@/types/api";
import { useDayClock } from "@/providers/dayClock";
import { findTimeBlocks } from "@/utils/timeBlocks";

type TimeBlock = NonNullable<DayTemplate["time_blocks"]>[number];

interface TimeBlocksSummaryProps {
  timeBlocks: TimeBlock[];
  dayDate?: string;
}

const normalizeTime = (time: string): string => time.slice(0, 5);

const formatTime = (time: string): string => {
  const [hourStr, minute] = normalizeTime(time).split(":");
  const hour = Number(hourStr);
  const ampm = hour >= 12 ? "p" : "a";
  const hour12 = hour % 12 || 12;
  return `${hour12}:${minute}${ampm}`;
};

const formatRange = (block: TimeBlock): string =>
  `${formatTime(block.start_time)} - ${formatTime(block.end_time)}`;

const TimeBlocksSummary: Component<TimeBlocksSummaryProps> = (props) => {
  const dayClock = useDayClock();
  const [now, setNow] = createSignal(new Date());

  onMount(() => {
    const interval = setInterval(() => setNow(new Date()), 60000);
    onCleanup(() => clearInterval(interval));
  });

  const found = createMemo(() =>
    findTimeBlocks(props.timeBlocks ?? [], props.dayDate, now(), dayClock()),
  );

  return (
    <Show when={(props.timeBlocks ?? []).length > 0}>
      <div class="flex flex-wrap items-center gap-2 text-[11px] text-amber-600/80">
        <Show
          when={found().current}
          fallback={
            <span class="text-amber-600/80">
              <span class="font-medium">Current:</span> No active block
            </span>
          }
        >
          {(block) => (
            <span>
              <span class="font-medium">Current:</span> {block().name} ({formatRange(block())})
            </span>
          )}
        </Show>
        <span class="text-amber-600/60">•</span>
        <Show
          when={found().next}
          fallback={
            <span class="text-amber-600/80">
              <span class="font-medium">Next:</span> No upcoming block
            </span>
          }
        >
          {(block) => (
            <span>
              <span class="font-medium">Next:</span> {block().name} ({formatRange(block())})
            </span>
          )}
        </Show>
      </div>
    </Show>
  );
};

export default TimeBlocksSummary;
