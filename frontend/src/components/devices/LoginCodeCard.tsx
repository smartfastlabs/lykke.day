import { Component, Show } from "solid-js";

import { Button } from "@/components/forms";
import type { LoginCode } from "@/types/api";

interface LoginCodeCardProps {
  loginCode: LoginCode;
  hasExpired: boolean;
  onRenew: () => void;
  onClose: () => void;
}

/** A code to scan or type on the device that should be signed in. */
const LoginCodeCard: Component<LoginCodeCardProps> = (props) => {
  const expiresAt = () =>
    new Date(props.loginCode.expires_at).toLocaleTimeString([], {
      hour: "numeric",
      minute: "2-digit",
    });

  return (
    <section
      aria-label="Add a device"
      class="space-y-5 rounded-2xl border border-amber-100/80 bg-white/90 p-6 text-center shadow-sm shadow-amber-900/5"
    >
      <Show
        when={!props.hasExpired}
        fallback={
          <>
            <p class="text-sm text-stone-600">This code has expired.</p>
            <Button onClick={() => props.onRenew()}>Get a new code</Button>
          </>
        }
      >
        <p class="text-sm text-stone-600">
          {props.loginCode.qr_code
            ? "Scan this with the other device's camera, or open Lykke there and type the code."
            : "Open Lykke on the other device and type this code."}
        </p>
        <Show when={props.loginCode.qr_code}>
          {(qrCode) => (
            <img
              src={qrCode()}
              alt="QR code to sign in"
              class="mx-auto w-56 max-w-full rounded-lg"
            />
          )}
        </Show>
        <p class="font-mono text-3xl font-semibold tracking-wider text-stone-800">
          {props.loginCode.code}
        </p>
        <p class="text-xs text-stone-500">Works once, until {expiresAt()}.</p>
        <Show when={!props.loginCode.qr_code}>
          <p class="text-xs text-stone-500">
            For a QR code, set WEB_DOMAIN to an address that your other devices
            can open. The README says how.
          </p>
        </Show>
      </Show>
      <Button variant="secondary" onClick={() => props.onClose()}>
        Close
      </Button>
    </section>
  );
};

export default LoginCodeCard;
