import { createMemo, type Accessor } from "solid-js";
import { useStreamingData } from "@/providers/streamingData";
import type { Task } from "@/types/api";

const isDone = (task: Task): boolean =>
  task.status === "COMPLETE" || task.status === "PUNT";

/** Whether nothing is left to do today, or undefined until that's known. */
export function useDayIsDone(): Accessor<boolean | undefined> {
  const { tasks, events, isPartLoading, now } = useStreamingData();
  return createMemo(() => {
    if (isPartLoading("tasks") || isPartLoading("calendar_entries")) {
      return undefined;
    }
    return (
      tasks().every(isDone) &&
      events().every((event) => {
        const start = new Date(event.starts_at);
        const end = event.ends_at ? new Date(event.ends_at) : null;
        // What has no end goes on for the rest of the day.
        return start < now() && end !== null && end < now();
      })
    );
  });
}
