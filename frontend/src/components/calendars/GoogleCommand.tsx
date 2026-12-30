import { Component } from "solid-js";

/** Google can only be connected on the machine itself, so the app shows how. */
const GoogleCommand: Component<{ does: string; command: string }> = (props) => (
  <p class="text-sm text-stone-600">
    {props.does}, run{" "}
    <code class="whitespace-nowrap rounded bg-stone-100 px-1.5 py-0.5 text-stone-800">
      {props.command}
    </code>{" "}
    in the lykke.day folder on the computer that runs Lykke.
  </p>
);

export default GoogleCommand;
