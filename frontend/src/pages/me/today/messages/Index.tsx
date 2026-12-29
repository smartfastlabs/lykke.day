import {
  Component,
  For,
  Show,
  createEffect,
  createMemo,
  createSignal,
  on,
  onCleanup,
} from "solid-js";
import MessageBubble from "@/components/messages/MessageBubble";
import SettingsPage from "@/components/shared/SettingsPage";
import { useStreamingData } from "@/providers/streamingData";

// Local models can be slow, but a reply that took this long probably isn't coming.
const REPLY_TIMEOUT_MS = 3 * 60 * 1000;

const TodayMessagesPage: Component = () => {
  const { messages, messagesLoading, sendMessage } = useStreamingData();
  const [draft, setDraft] = createSignal("");
  const [isSending, setIsSending] = createSignal(false);
  const [now, setNow] = createSignal(Date.now());
  let end: globalThis.HTMLDivElement | undefined;

  const clock = setInterval(() => setNow(Date.now()), 10_000);
  onCleanup(() => clearInterval(clock));

  const isWaiting = createMemo(() => {
    const last = messages().at(-1);
    if (last?.role !== "user") return false;
    return now() - new Date(last.created_at).getTime() < REPLY_TIMEOUT_MS;
  });

  createEffect(
    on([() => messages().length, isWaiting], () =>
      end?.scrollIntoView?.({ block: "nearest" }),
    ),
  );

  const handleSend = async () => {
    const content = draft().trim();
    if (!content || isSending()) return;
    setIsSending(true);
    try {
      await sendMessage(content);
      setDraft("");
    } catch {
      // The API layer already showed the error. Keep the draft so it can be resent.
    } finally {
      setIsSending(false);
    }
  };

  return (
    <SettingsPage heading="Messages">
      <Show
        when={!messagesLoading() || messages().length > 0}
        fallback={<div class="text-center text-gray-500 py-8">Loading...</div>}
      >
        <ul class="space-y-3" aria-live="polite">
          <For
            each={messages()}
            fallback={
              <li class="py-6 text-center text-sm text-stone-500">
                Ask a question, or say what you need to get done today.
              </li>
            }
          >
            {(message) => <MessageBubble message={message} />}
          </For>
          <Show when={isWaiting()}>
            <li class="text-sm text-stone-400">Thinking…</li>
          </Show>
        </ul>
        <div ref={end} />
      </Show>

      <form
        class="mt-6 flex items-end gap-2"
        onSubmit={(event) => {
          event.preventDefault();
          void handleSend();
        }}
      >
        <textarea
          aria-label="Message"
          placeholder="Message Lykke"
          rows={2}
          maxLength={10_000}
          value={draft()}
          onInput={(event) => setDraft(event.currentTarget.value)}
          onKeyDown={(event) => {
            // isComposing: Enter also confirms a word in Japanese, Chinese and Korean.
            if (event.key !== "Enter" || event.shiftKey || event.isComposing) return;
            event.preventDefault();
            void handleSend();
          }}
          class="flex-1 resize-none rounded-2xl border border-amber-100/80 bg-white/90 px-4 py-3 text-base text-stone-700 placeholder-stone-400 shadow-sm focus:border-amber-200 focus:outline-none focus:ring-2 focus:ring-amber-200/70"
        />
        <button
          type="submit"
          disabled={isSending() || !draft().trim()}
          class="rounded-full bg-stone-900 px-5 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-stone-800 disabled:cursor-not-allowed disabled:opacity-60"
        >
          Send
        </button>
      </form>
    </SettingsPage>
  );
};

export default TodayMessagesPage;
