import { useNavigate } from "@solidjs/router";
import { Show, createEffect, createMemo, type ParentProps } from "solid-js";

import { useAuth } from "@/providers/auth";
import { StreamingDataProvider } from "@/providers/streamingData";
import TimezoneMismatchPrompt from "@/components/shared/TimezoneMismatchPrompt";

function AuthenticatedBoundary(props: ParentProps) {
  const navigate = useNavigate();
  const { settings, isLoading, error } = useAuth();

  const isUnauthenticated = createMemo(() => !isLoading() && settings() === null);

  createEffect(() => {
    if (isUnauthenticated()) {
      navigate("/login", { replace: true });
    }
  });

  if (error()) {
    return (
      <div class="p-8 text-center text-red-500">
        Unable to load your account right now. Please try again.
      </div>
    );
  }

  return (
    <Show
      when={!isLoading() && Boolean(settings())}
      fallback={
        <div class="p-8 text-center text-gray-400">
          {isUnauthenticated() ? "Redirecting..." : "Loading..."}
        </div>
      }
    >
      <StreamingDataProvider>
        <TimezoneMismatchPrompt />
        {props.children}
      </StreamingDataProvider>
    </Show>
  );
}

export function AuthGuard(props: ParentProps) {
  return <AuthenticatedBoundary>{props.children}</AuthenticatedBoundary>;
}
