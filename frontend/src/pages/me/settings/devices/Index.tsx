import {
  Component,
  For,
  Show,
  createEffect,
  createResource,
  createSignal,
  onCleanup,
} from "solid-js";

import DeviceRow from "@/components/devices/DeviceRow";
import LoginCodeCard from "@/components/devices/LoginCodeCard";
import SettingsPage from "@/components/shared/SettingsPage";
import type { LoginCode } from "@/types/api";
import { authAPI } from "@/utils/api";

const CHECK_EVERY_MS = 3000;

const DevicesPage: Component = () => {
  const [devices, { mutate, refetch }] = createResource(() =>
    authAPI.listDevices(),
  );
  const [knownIds, setKnownIds] = createSignal<ReadonlySet<string>>(new Set());
  const [loginCode, setLoginCode] = createSignal<LoginCode | null>(null);
  const [hasExpired, setHasExpired] = createSignal(false);
  const [editingId, setEditingId] = createSignal<string | null>(null);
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
        // Browsers only tell what kind of device it is, so ask what to call it.
        setEditingId(added.id);
        setMessage(`${added.name} is signed in. What do you call it?`);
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

  const handleRename = (id: string, name: string) =>
    run(async () => {
      const renamed = await authAPI.renameDevice(id, name);
      mutate((all) => all?.map((device) => (device.id === id ? renamed : device)));
      setEditingId(null);
    });

  const handleCancel = () => {
    setEditingId(null);
    setMessage("");
  };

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
                <DeviceRow
                  device={device}
                  isEditing={editingId() === device.id}
                  isBusy={isBusy()}
                  onEdit={() => setEditingId(device.id)}
                  onCancel={handleCancel}
                  onRename={(name) => void handleRename(device.id, name)}
                  onRemove={() => void handleRemove(device.id, device.name)}
                />
              )}
            </For>
          </ul>
        </Show>
      </div>
    </SettingsPage>
  );
};

export default DevicesPage;
