import { fireEvent, render, screen, waitFor } from "@solidjs/testing-library";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import DevicesPage from "./Index";

const { createLoginCode, listDevices, removeDevice, renameDevice } = vi.hoisted(() => ({
  createLoginCode: vi.fn(),
  listDevices: vi.fn(),
  removeDevice: vi.fn(),
  renameDevice: vi.fn(),
}));

vi.mock("@/utils/api", () => ({
  authAPI: { createLoginCode, listDevices, removeDevice, renameDevice },
}));
vi.mock("@solidjs/router", () => ({ useNavigate: () => vi.fn() }));

const NOW = new Date("2026-03-10T09:00:00Z");
const device = (id: string, name: string, is_current = false) => ({
  id,
  name,
  is_current,
  created_at: NOW.toISOString(),
  last_seen_at: NOW.toISOString(),
});
const mac = device("1", "Mac, Safari", true);
const phone = device("2", "iPhone, Safari");

const code = (value: string, qr_code: string | null = "data:image/svg+xml,x") => ({
  code: value,
  qr_code,
  expires_at: new Date(Date.now() + 10 * 60_000).toISOString(),
});
const click = (name: string) =>
  fireEvent.click(screen.getByRole("button", { name }));

describe("DevicesPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.useFakeTimers({ now: NOW, shouldAdvanceTime: true });
    listDevices.mockResolvedValue([mac]);
    createLoginCode.mockImplementation(() => Promise.resolve(code("k7m2-p9xd")));
  });
  afterEach(() => vi.useRealTimers());

  it("shows a code until a new device has used it", async () => {
    render(() => <DevicesPage />);
    expect(await screen.findByText("This device")).toBeTruthy();
    click("Add device");
    expect(await screen.findByText("k7m2-p9xd")).toBeTruthy();
    expect(screen.getByAltText("QR code to sign in")).toBeTruthy();

    await vi.advanceTimersByTimeAsync(6000);
    expect(screen.getByText("k7m2-p9xd")).toBeTruthy();

    listDevices.mockResolvedValue([mac, phone]);
    await vi.advanceTimersByTimeAsync(3000);
    expect(screen.getByText(/^iPhone, Safari is signed in\./)).toBeTruthy();
    expect(screen.queryByText("k7m2-p9xd")).toBeNull();

    const calls = listDevices.mock.calls.length;
    await vi.advanceTimersByTimeAsync(9000);
    expect(listDevices).toHaveBeenCalledTimes(calls);
  });

  it("asks what to call a device that was just added", async () => {
    renameDevice.mockResolvedValue({ ...phone, name: "Work phone" });
    render(() => <DevicesPage />);
    click("Add device");
    await screen.findByText("k7m2-p9xd");
    listDevices.mockResolvedValue([mac, phone]);
    await vi.advanceTimersByTimeAsync(3000);

    const field = screen.getByLabelText("Device name");
    expect(field).toHaveProperty("value", "iPhone, Safari");
    expect(document.activeElement).toBe(field);
    fireEvent.input(field, { target: { value: " Work phone " } });
    click("Save");

    expect(await screen.findByText("Work phone")).toBeTruthy();
    expect(renameDevice).toHaveBeenCalledWith("2", "Work phone");
    expect(screen.queryByLabelText("Device name")).toBeNull();
  });

  it("renames any device, also this one", async () => {
    renameDevice.mockRejectedValueOnce(new Error("Can't reach Lykke"));
    renameDevice.mockResolvedValue({ ...mac, name: "Desk" });
    render(() => <DevicesPage />);
    await screen.findByText("Mac, Safari");

    click("Rename Mac, Safari");
    click("Cancel");
    expect(renameDevice).not.toHaveBeenCalled();

    click("Rename Mac, Safari");
    const field = screen.getByLabelText("Device name");
    fireEvent.input(field, { target: { value: "  " } });
    expect(screen.getByRole("button", { name: "Save" })).toHaveProperty("disabled", true);

    // What was typed stays there when it can't be saved.
    fireEvent.input(field, { target: { value: "Desk" } });
    click("Save");
    await waitFor(() => expect(renameDevice).toHaveBeenCalledTimes(1));
    expect(screen.getByLabelText("Device name")).toHaveProperty("value", "Desk");

    await waitFor(() =>
      expect(screen.getByRole("button", { name: "Save" })).toHaveProperty("disabled", false),
    );
    click("Save");
    expect(await screen.findByText("Desk")).toBeTruthy();
    expect(screen.getByText("This device")).toBeTruthy();
  });

  it("offers another code once one has expired", async () => {
    render(() => <DevicesPage />);
    click("Add device");
    await screen.findByText("k7m2-p9xd");

    await vi.advanceTimersByTimeAsync(10 * 60_000 + 3000);
    expect(screen.getByText("This code has expired.")).toBeTruthy();
    expect(screen.queryByText("k7m2-p9xd")).toBeNull();

    createLoginCode.mockImplementation(() => Promise.resolve(code("w3rt-y5zn")));
    click("Get a new code");
    expect(await screen.findByText("w3rt-y5zn")).toBeTruthy();
  });

  it("leaves out devices that signed out in the meantime", async () => {
    listDevices.mockResolvedValue([mac, phone]);
    render(() => <DevicesPage />);
    await screen.findByText("iPhone, Safari");

    listDevices.mockResolvedValue([mac]);
    click("Add device");
    await screen.findByText("k7m2-p9xd");
    expect(screen.queryByText("iPhone, Safari")).toBeNull();
  });

  it("explains why there is no QR code", async () => {
    createLoginCode.mockImplementation(() =>
      Promise.resolve(code("k7m2-p9xd", null)),
    );
    render(() => <DevicesPage />);
    click("Add device");

    expect(await screen.findByText(/set WEB_DOMAIN/)).toBeTruthy();
    expect(screen.queryByAltText("QR code to sign in")).toBeNull();
  });

  it("signs another device out, but not itself", async () => {
    listDevices.mockResolvedValue([mac, phone]);
    removeDevice.mockResolvedValue(undefined);
    render(() => <DevicesPage />);
    await screen.findByText("iPhone, Safari");
    expect(
      screen.queryByRole("button", { name: "Sign out Mac, Safari" }),
    ).toBeNull();

    listDevices.mockResolvedValue([mac]);
    click("Sign out iPhone, Safari");

    await waitFor(() =>
      expect(screen.getByText("iPhone, Safari is signed out.")).toBeTruthy(),
    );
    expect(removeDevice).toHaveBeenCalledWith("2");
    expect(screen.queryByText("iPhone, Safari")).toBeNull();
  });
});
