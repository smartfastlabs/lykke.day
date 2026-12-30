import { createEffect, createSignal } from "solid-js";
import { useLocation, useNavigate } from "@solidjs/router";
import { Input, SubmitButton, FormError } from "@/components/forms";
import ModalPage from "@/components/shared/ModalPage";
import { useAuth } from "@/providers/auth";
import { authAPI } from "@/utils/api";

export default function Login() {
  const navigate = useNavigate();
  const location = useLocation();
  const { isAuthenticated, refetch } = useAuth();
  const [code, setCode] = createSignal("");
  const [error, setError] = createSignal("");
  const [isLoading, setIsLoading] = createSignal(false);

  // Also when a device that is signed in already scans a code, which then stays unused.
  createEffect(() => {
    if (isAuthenticated()) navigate("/me", { replace: true });
  });

  // A QR code opens /login#code=... It isn't used until somebody clicks, because some
  // apps open links just to show a preview.
  createEffect(() => {
    const scanned = new URLSearchParams(location.hash.slice(1)).get("code");
    if (!scanned) return;
    setCode(scanned);
    setError("");
  });

  const handleSubmit = async (e: Event) => {
    e.preventDefault();
    setError("");

    if (!code().trim()) {
      setError("Enter your code");
      return;
    }

    setIsLoading(true);

    try {
      await authAPI.login(code());
      await refetch();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Unable to sign in");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <ModalPage subtitle="A soft landing to start your day with intention.">
      <form onSubmit={handleSubmit} class="space-y-6">
        <Input
          id="code"
          placeholder="Code"
          value={code}
          onChange={setCode}
          autocomplete="one-time-code"
          maxLength={50}
          isCode
        />

        <FormError error={error()} />

        <SubmitButton
          isLoading={isLoading()}
          loadingText="Signing in..."
          text="Sign in"
        />

        <p class="text-sm text-center text-stone-500">
          Get a code on a device that's signed in, under Settings → Devices. Or
          run <code class="text-stone-700">make login</code> in the lykke.day
          folder on the computer that runs Lykke.
        </p>
      </form>
    </ModalPage>
  );
}
