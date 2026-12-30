import { fireEvent, render, screen, waitFor } from "@solidjs/testing-library";
import { beforeEach, describe, expect, it, vi } from "vitest";
import Login from "./Login";

const { login, navigate, refetch } = vi.hoisted(() => ({
  login: vi.fn(),
  navigate: vi.fn(),
  refetch: vi.fn(),
}));

vi.mock("@/utils/api", () => ({ authAPI: { login } }));
vi.mock("@/providers/auth", () => ({ useAuth: () => ({ refetch }) }));
vi.mock("@solidjs/router", () => ({
  useNavigate: () => navigate,
  A: (props: { children: unknown }) => props.children,
}));

const submit = (password: string) => {
  render(() => <Login />);
  fireEvent.input(screen.getByPlaceholderText("Password"), {
    target: { value: password },
  });
  fireEvent.click(screen.getByRole("button", { name: "Sign in" }));
};

describe("Login", () => {
  beforeEach(() => vi.clearAllMocks());

  it("signs in with just a password", async () => {
    login.mockResolvedValue(undefined);
    submit("k7m2p-x9dqr");

    await waitFor(() => expect(navigate).toHaveBeenCalledWith("/me"));
    expect(login).toHaveBeenCalledWith("k7m2p-x9dqr");
    expect(refetch).toHaveBeenCalled();
  });

  it("shows why it failed and stays put", async () => {
    login.mockRejectedValue(new Error("Wrong password"));
    submit("nope");

    expect(await screen.findByText("Wrong password")).toBeTruthy();
    expect(navigate).not.toHaveBeenCalled();
  });
});
