import { fireEvent, render, screen, waitFor } from "@solidjs/testing-library";
import { createSignal } from "solid-js";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { Message } from "@/types/api";
import TodayMessagesPage from "./Index";

const { sendMessage } = vi.hoisted(() => ({ sendMessage: vi.fn() }));
const [messages, setMessages] = createSignal<Message[]>([]);

vi.mock("@/providers/streamingData", () => ({
  useStreamingData: () => ({
    messages: () => messages(),
    messagesLoading: () => false,
    sendMessage,
  }),
}));
vi.mock("@solidjs/router", () => ({
  A: (props: { children: unknown }) => props.children,
  useNavigate: () => vi.fn(),
}));

const message = (id: string, role: string, content: string): Message => ({
  id,
  user_id: "u",
  role,
  content,
  created_at: new Date().toISOString(),
});

const box = () => screen.getByLabelText("Message") as globalThis.HTMLTextAreaElement;

describe("TodayMessagesPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    setMessages([]);
  });

  it("sends with Enter, but not with Shift+Enter", async () => {
    sendMessage.mockResolvedValue(undefined);
    render(() => <TodayMessagesPage />);

    fireEvent.input(box(), { target: { value: " Call mom " } });
    fireEvent.keyDown(box(), { key: "Enter", shiftKey: true });
    expect(sendMessage).not.toHaveBeenCalled();

    fireEvent.keyDown(box(), { key: "Enter" });
    await waitFor(() => expect(box().value).toBe(""));
    expect(sendMessage).toHaveBeenCalledExactlyOnceWith("Call mom");
  });

  it("keeps the draft when sending fails", async () => {
    sendMessage.mockRejectedValue(new Error("offline"));
    render(() => <TodayMessagesPage />);

    fireEvent.input(box(), { target: { value: "Call mom" } });
    fireEvent.click(screen.getByRole("button", { name: "Send" }));

    await waitFor(() => expect(sendMessage).toHaveBeenCalled());
    expect(box().value).toBe("Call mom");
  });

  it("shows it is thinking until the reply arrives", () => {
    setMessages([message("1", "user", "Call mom")]);
    render(() => <TodayMessagesPage />);
    expect(screen.getByText("Thinking…")).toBeTruthy();

    setMessages((all) => [...all, message("2", "assistant", "Added it.")]);

    expect(screen.getByText("Added it.")).toBeTruthy();
    expect(screen.queryByText("Thinking…")).toBeNull();
  });
});
