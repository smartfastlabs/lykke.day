import { fireEvent, render, screen, waitFor } from "@solidjs/testing-library";
import { createSignal } from "solid-js";
import { beforeEach, describe, expect, it, vi } from "vitest";
import Login from "./Login";

const { location, login, navigate, refetch } = vi.hoisted(() => ({
  location: { hash: "" },
  login: vi.fn(),
  navigate: vi.fn(),
  refetch: vi.fn(),
}));
const [isAuthenticated, setIsAuthenticated] = createSignal(false);

vi.mock("@/utils/api", () => ({ authAPI: { login } }));
vi.mock("@/providers/auth", () => ({
  useAuth: () => ({ isAuthenticated: () => isAuthenticated(), refetch }),
}));
vi.mock("@solidjs/router", () => ({
  useLocation: () => location,
  useNavigate: () => navigate,
}));

const field = () => screen.getByPlaceholderText("Code");
const signIn = () =>
  fireEvent.click(screen.getByRole("button", { name: "Sign in" }));

describe("Login", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    location.hash = "";
    setIsAuthenticated(false);
    refetch.mockImplementation(() => setIsAuthenticated(true));
  });

  it("signs in with a typed code", async () => {
    login.mockResolvedValue(undefined);
    render(() => <Login />);
    fireEvent.input(field(), { target: { value: "k7m2-p9xd" } });
    signIn();

    await waitFor(() =>
      expect(navigate).toHaveBeenCalledWith("/me", { replace: true }),
    );
    expect(login).toHaveBeenCalledWith("k7m2-p9xd");
  });

  it("fills in a scanned code, and only uses it after a click", async () => {
    login.mockResolvedValue(undefined);
    location.hash = "#code=k7m2-p9xd";
    render(() => <Login />);

    expect(field()).toHaveProperty("value", "k7m2-p9xd");
    expect(login).not.toHaveBeenCalled();

    signIn();
    await waitFor(() => expect(login).toHaveBeenCalledWith("k7m2-p9xd"));
  });

  it("goes on without using the code when already signed in", () => {
    location.hash = "#code=k7m2-p9xd";
    setIsAuthenticated(true);
    render(() => <Login />);

    expect(navigate).toHaveBeenCalledWith("/me", { replace: true });
    expect(login).not.toHaveBeenCalled();
  });

  it("asks for a code before trying", async () => {
    render(() => <Login />);
    signIn();

    expect(await screen.findByText("Enter your code")).toBeTruthy();
    expect(login).not.toHaveBeenCalled();
  });

  it("shows why it failed and stays put", async () => {
    login.mockRejectedValue(new Error("That code doesn't work."));
    render(() => <Login />);
    fireEvent.input(field(), { target: { value: "nope" } });
    signIn();

    expect(await screen.findByText("That code doesn't work.")).toBeTruthy();
    expect(navigate).not.toHaveBeenCalled();
  });
});
