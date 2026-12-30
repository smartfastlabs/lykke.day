import { createMemo, type Accessor } from "solid-js";
import { useOptionalAuth } from "@/providers/auth";
import { DayClock } from "@/utils/dates";

/** Get what tells which day a moment belongs to, according to the settings. */
export function useDayClock(): Accessor<DayClock> {
  const auth = useOptionalAuth();
  const dayStartsAt = createMemo(() => auth?.settings()?.day_starts_at);
  return createMemo(() => new DayClock(dayStartsAt()));
}
