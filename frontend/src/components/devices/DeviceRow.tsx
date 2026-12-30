import { Component, Show, createSignal, onMount } from "solid-js";

import { Button, Input } from "@/components/forms";
import type { Device } from "@/types/api";
import { timeAgo } from "@/utils/timeAgo";

interface DeviceRowProps {
  device: Device;
  isEditing: boolean;
  isBusy: boolean;
  onEdit: () => void;
  onCancel: () => void;
  onRename: (name: string) => void;
  onRemove: () => void;
}

const NameForm: Component<DeviceRowProps> = (props) => {
  // eslint-disable-next-line solid/reactivity -- only what to start with
  const [name, setName] = createSignal(props.device.name);
  let form: globalThis.HTMLFormElement | undefined;

  // Selected, so that typing replaces a name such as "iPhone, Safari".
  onMount(() => {
    const field = form?.querySelector("input");
    field?.focus();
    field?.select();
  });

  const handleSubmit = (event: Event) => {
    event.preventDefault();
    if (name().trim()) props.onRename(name().trim());
  };

  return (
    <form
      ref={form}
      onSubmit={handleSubmit}
      onKeyDown={(event) => event.key === "Escape" && props.onCancel()}
      class="space-y-3"
    >
      <Input
        id={`device-name-${props.device.id}`}
        placeholder="Device name"
        value={name}
        onChange={setName}
        autocomplete="off"
        maxLength={100}
        required
      />
      <div class="flex gap-3">
        <Button variant="secondary" onClick={() => props.onCancel()}>
          Cancel
        </Button>
        <Button type="submit" disabled={props.isBusy || !name().trim()}>
          Save
        </Button>
      </div>
    </form>
  );
};

const buttonClass =
  "rounded-full border border-amber-100/80 bg-white/80 px-4 py-2 text-sm font-medium transition hover:bg-white disabled:opacity-60";

/** A signed-in device, which can be renamed, and signed out from another one. */
const DeviceRow: Component<DeviceRowProps> = (props) => (
  <li class="px-5 py-4">
    <Show when={!props.isEditing} fallback={<NameForm {...props} />}>
      <div class="flex flex-wrap items-center justify-between gap-x-4 gap-y-3">
        <div class="min-w-0">
          <span class="block truncate text-sm font-semibold text-stone-700">
            {props.device.name}
          </span>
          <span class="text-xs text-stone-500">
            {props.device.is_current
              ? "This device"
              : `Last used ${timeAgo(props.device.last_seen_at)}`}
          </span>
        </div>
        <div class="flex shrink-0 gap-2">
          <button
            type="button"
            aria-label={`Rename ${props.device.name}`}
            disabled={props.isBusy}
            onClick={() => props.onEdit()}
            class={`${buttonClass} text-amber-700 hover:border-amber-200`}
          >
            Rename
          </button>
          <Show when={!props.device.is_current}>
            <button
              type="button"
              aria-label={`Sign out ${props.device.name}`}
              disabled={props.isBusy}
              onClick={() => props.onRemove()}
              class={`${buttonClass} text-rose-700 hover:border-rose-200`}
            >
              Sign out
            </button>
          </Show>
        </div>
      </div>
    </Show>
  </li>
);

export default DeviceRow;
