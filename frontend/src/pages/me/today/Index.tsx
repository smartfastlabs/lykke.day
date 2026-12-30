import { Component, Show, createMemo, createEffect } from "solid-js";
import { useNavigate, useLocation } from "@solidjs/router";
import { useStreamingData } from "@/providers/streamingData";
import { useDayIsDone } from "@/components/today/useDayIsDone";
import {
  TasksSection,
  EventsSection,
  RoutineSummary,
  RemindersSummary,
  AlarmsSummary,
  UpcomingSection,
  RightNowSection,
  NeedsAttentionSection,
} from "@/components/today";
import { getShowTodayCookie } from "@/utils/cookies";
import { filterVisibleTasks } from "@/utils/tasks";
import { isAllDayEvent } from "@/utils/events";

export const TodayPage: Component = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const {
    tasks,
    events,
    reminders,
    alarms,
    routines,
    isPartLoading,
    now,
  } = useStreamingData();
  const dayIsDone = useDayIsDone();

  const allTasks = createMemo(() => tasks() ?? []);
  const allEvents = createMemo(() => events() ?? []);
  const allReminders = createMemo(() => reminders() ?? []);
  const allAlarms = createMemo(() => alarms() ?? []);
  const allRoutines = createMemo(() => routines() ?? []);

  // Redirect to /me/thats-all-for-today if it's end of day, unless user
  // chose "Back to home" from thats-all (short-lived cookie set).
  createEffect(() => {
    if (!dayIsDone() || location.pathname === "/me/thats-all-for-today")
      return;
    if (getShowTodayCookie()) {
      return; // stay on /me, show today view
    }
    navigate("/me/thats-all-for-today", { replace: true });
  });

  const upcomingEventIds = createMemo(() => {
    const currentTime = now();
    const windowEnd = new Date(currentTime.getTime() + 1000 * 30 * 60);
    return new Set(
      allEvents()
        .filter((event) => {
          if (isAllDayEvent(event)) return false;
          const start = new Date(event.starts_at);
          const end = event.ends_at ? new Date(event.ends_at) : null;
          if (start <= currentTime && (!end || end >= currentTime)) {
            return false;
          }
          return start >= currentTime && start <= windowEnd;
        })
        .map((event) => event.id)
        .filter((id): id is string => Boolean(id)),
    );
  });

  const rightNowTaskIds = createMemo(() => {
    return new Set(
      allTasks()
        .filter((task) => task.timing_status === "past-due")
        .map((task) => task.id)
        .filter((id): id is string => Boolean(id)),
    );
  });

  const upcomingTaskIds = createMemo(() => {
    return new Set(
      allTasks()
        .filter((task) => task.timing_status === "inactive")
        .map((task) => task.id)
        .filter((id): id is string => Boolean(id)),
    );
  });

  const needsAttentionTaskIds = createMemo(() => {
    return new Set(
      allTasks()
        .filter((task) => task.timing_status === "needs_attention")
        .map((task) => task.id)
        .filter((id): id is string => Boolean(id)),
    );
  });

  const eventsForSections = createMemo(() =>
    allEvents().filter((event) => {
      if (isAllDayEvent(event)) return true;
      if (new Date(event.starts_at) < now()) return false;
      return !event.id || !upcomingEventIds().has(event.id);
    }),
  );

  const tasksForSections = createMemo(() => {
    const ids = new Set<string>();
    rightNowTaskIds().forEach((id) => ids.add(id));
    upcomingTaskIds().forEach((id) => ids.add(id));
    needsAttentionTaskIds().forEach((id) => ids.add(id));
    return filterVisibleTasks(allTasks()).filter((task) => {
      const taskId = task.id;
      if (!taskId) return true;
      if (ids.has(taskId)) return false;
      return true;
    });
  });

  const isEventsLoading = createMemo(() => isPartLoading("calendar_entries"));
  const isTasksLoading = createMemo(() => isPartLoading("tasks"));
  const isRoutinesLoading = createMemo(() => isPartLoading("routines"));
  const isDayLoading = createMemo(() => isPartLoading("day"));
  const isTasksOrEventsLoading = createMemo(
    () => isTasksLoading() || isEventsLoading(),
  );
  const isTasksOrRoutinesLoading = createMemo(
    () => isTasksLoading() || isRoutinesLoading(),
  );

  return (
    <>
      <div class="mb-3">
        <RightNowSection
          events={allEvents()}
          tasks={allTasks()}
          isLoading={isTasksOrEventsLoading()}
        />
      </div>
      <div class="mb-3">
        <UpcomingSection
          events={allEvents()}
          tasks={allTasks()}
          isLoading={isTasksOrEventsLoading()}
        />
      </div>
      <div class="mb-3">
        <NeedsAttentionSection
          tasks={allTasks()}
          isLoading={isTasksLoading()}
        />
      </div>
      <Show when={isTasksLoading() || allReminders().length > 0}>
        <div class="mb-6">
          <RemindersSummary
            reminders={allReminders()}
            href="/me/today/reminders"
            isLoading={isTasksLoading()}
          />
        </div>
      </Show>
      <Show when={isDayLoading() || allAlarms().length > 0}>
        <div class="mb-6">
          <AlarmsSummary
            alarms={allAlarms()}
            href="/me/today/alarms"
            isLoading={isDayLoading()}
          />
        </div>
      </Show>
      <div class="mb-6 flex flex-col md:flex-row gap-4">
        <Show when={isEventsLoading() || eventsForSections().length > 0}>
          <div class="w-full md:w-1/2">
            <EventsSection
              events={eventsForSections()}
              href="/me/today/events"
              isLoading={isEventsLoading()}
            />
          </div>
        </Show>
        <div
          class={
            isEventsLoading() || eventsForSections().length > 0
              ? "w-full md:w-1/2"
              : "w-full"
          }
        >
          <TasksSection
            tasks={tasksForSections()}
            href="/me/today/tasks"
            isLoading={isTasksLoading()}
          />
        </div>
      </div>

      <div class="mb-6">
        <RoutineSummary
          tasks={allTasks()}
          routines={allRoutines()}
          isLoading={isTasksOrRoutinesLoading()}
        />
      </div>
    </>
  );
};

export default TodayPage;
