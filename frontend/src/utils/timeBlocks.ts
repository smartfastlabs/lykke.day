import type { DayTemplate } from "@/types/api";
import type { DayClock } from "@/utils/dates";

type TimeBlock = NonNullable<DayTemplate["time_blocks"]>[number];

/** Find the block a day is in, if any, and the one after that. */
export function findTimeBlocks(
  timeBlocks: TimeBlock[],
  dayDate: string | undefined,
  now: Date,
  clock: DayClock,
): { current: TimeBlock | null; next: TimeBlock | null } {
  const blocks = timeBlocks
    .map((block) => {
      const start = clock.minutesInto(block.start_time);
      const end = Math.max(clock.minutesInto(block.end_time), start + 1);
      return { block, start, end };
    })
    .sort((a, b) => a.start - b.start);

  if (dayDate !== clock.today(now)) {
    return { current: null, next: blocks[0]?.block ?? null };
  }
  const minutes = clock.minutesInto(now);
  return {
    current:
      blocks.find(({ start, end }) => minutes >= start && minutes < end)
        ?.block ?? null,
    next: blocks.find(({ start }) => start > minutes)?.block ?? null,
  };
}
