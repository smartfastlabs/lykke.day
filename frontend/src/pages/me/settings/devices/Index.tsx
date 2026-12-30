import {
  Component,
  For,
  Show,
  createEffect,
  createResource,
  createSignal,
  onCleanup,
} from "solid-js";

import LoginCodeCard from "@/components/devices/LoginCodeCard";
import SettingsPage from "@/components/shared/SettingsPage";
import type { LoginCode } from "@/types/api";
import { authAPI } from "@/utils/api";
import { timeAgo } from "@/utils/timeAgo";

const CHECK_EVERY_MS = 3000;

const DevicesPage: Component = () => {
  const [devices, { mutate, refetch }] = createResource(() =>
    authAPI.listDevices(),
  );
  const [knownIds, setKnownIds] = createSignal<ReadonlySet<string>>(new Set());
  const [loginCode, setLoginCode] = createSignal<LoginCode | null>(null);
  const [hasExpired, setHasExpired] = createSignal(false);
  const [message, setMessage] = createSignal("");
  const [isBusy, setIsBusy] = createSignal(false);

  // While a code is shown, wait for the device that uses it.
  createEffect(() => {
    const current = loginCode();
    if (!current || hasExpired()) return;
    const known = knownIds();

    const check = async () => {
      const found = await authAPI
        .listDevices({ suppressError: true })
        .catch(() => null);
      // The code may have been replaced in the meantime.
      if (loginCode() !== current) return;
      const added = found?.find((device) => !known.has(device.id));
      if (found && added) {
        mutate(found);
        setLoginCode(null);
        setMessage(`${added.name} is signed in.`);
      } else if (Date.now() >= new Date(current.expires_at).getTime()) {
        setHasExpired(true);
      }
    };
    // eslint-disable-next-line solid/reactivity -- a timer, which doesn't track anything
    const timer = window.setInterval(() => void check(), CHECK_EVERY_MS);
    onCleanup(() => window.clearInterval(timer));
  });

  const run = async (action: () => Promise<void>) => {
    setMessage("");
    setIsBusy(true);
    try {
      await action();
    } catch {
      // The API client has already said what went wrong.
    } finally {
      setIsBusy(false);
    }
  };

  const handleAdd = () =>
    run(async () => {
      // So that only a device that comes after this counts as new.
      const before = await authAPI.listDevices();
      mutate(before);
      const created = await authAPI.createLoginCode();
      setKnownIds(new Set(before.map((device) => device.id)));
      setHasExpired(false);
      setLoginCode(created);
    });

  const handleRemove = (id: string, name: string) =>
    run(async () => {
      await authAPI.removeDevice(id);
      // Signing a device out also ends the code.
      setLoginCode(null);
      await refetch();
      setMessage(`${name} is signed out.`);
    });

  return (
    <SettingsPage
      heading="Devices"
      actionButtons={
        loginCode() ? [] : [{ label: "Add device", onClick: () => void handleAdd() }]
      }
      bottomLink={{ label: "Back to Settings", url: "/me/settings" }}
    >
      <div class="space-y-5">
        <Show when={loginCode()}>
          {(current) => (
            <LoginCodeCard
              loginCode={current()}
              hasExpired={hasExpired()}
              onRenew={() => void handleAdd()}
              onClose={() => setLoginCode(null)}
            />
          )}
        </Show>

        <Show when={message()}>
          <p
            role="status"
            class="rounded-lg border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-800"
          >
            {message()}
          </p>
        </Show>

        <Show
          when={!devices.error}
          fallback={
            <p class="py-8 text-center text-sm text-stone-500">
              Couldn't load your devices. Try again in a moment.
            </p>
          }
        >
          <ul class="overflow-hidden rounded-2xl border border-amber-100/80 bg-white/80 shadow-sm shadow-amber-900/5 divide-y divide-amber-100/60">
            <For each={devices.latest}>
              {(device) => (
                <li class="flex items-center justify-between gap-4 px-5 py-4">
                  <div class="min-w-0">
                    <span class="block truncate text-sm font-semibold text-stone-700">
                      {device.name}
                    </span>
                    <span class="text-xs text-stone-500">
                      {device.is_current
                        ? "This device"
                        : `Last used ${timeAgo(device.last_seen_at)}`}
                    </span>
                  </div>
                  <Show when={!device.is_current}>
                    <button
                      type="button"
                      aria-label={`Sign out ${device.name}`}
                      disabled={isBusy()}
                      onClick={() => void handleRemove(device.id, device.name)}
                      class="shrink-0 rounded-full border border-amber-100/80 bg-white/80 px-4 py-2 text-sm font-medium text-rose-700 transition hover:border-rose-200 hover:bg-white disabled:opacity-60"
                    >
                      Sign out
                    </button>
                  </Show>
                </li>
              )}
            </For>
          </ul>
        </Show>
      </div>
    </SettingsPage>
  );
};

export default DevicesPage;
