import { createSignal } from "solid-js";
import { useNavigate } from "@solidjs/router";
import { Input, SubmitButton, FormError } from "@/components/forms";
import ModalPage from "@/components/shared/ModalPage";
import { useAuth } from "@/providers/auth";
import { authAPI } from "@/utils/api";

export default function Login() {
  const navigate = useNavigate();
  const { refetch } = useAuth();
  const [password, setPassword] = createSignal("");
  const [error, setError] = createSignal("");
  const [isLoading, setIsLoading] = createSignal(false);

  const handleSubmit = async (e: Event) => {
    e.preventDefault();
    setError("");

    if (!password().trim()) {
      setError("Enter your password");
      return;
    }

    setIsLoading(true);

    try {
      await authAPI.login(password());
      // Refresh auth context so AuthGuard doesn't bounce us back to /login.
      await refetch();
      navigate("/me");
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
          id="password"
          type="password"
          placeholder="Password"
          value={password}
          onChange={setPassword}
          autocomplete="current-password"
        />

        <FormError error={error()} />

        <SubmitButton
          isLoading={isLoading()}
          loadingText="Signing in..."
          text="Sign in"
        />

        <p class="text-sm text-center text-stone-500">
          Forgot it? Run{" "}
          <code class="text-stone-700">make reset-password</code> in the
          lykke.day folder on the computer that runs Lykke.
        </p>
      </form>
    </ModalPage>
  );
}
