import { A } from "@solidjs/router";
import type { Component } from "solid-js";
import type { Message } from "@/types/api";

const formatTime = (value: string): string => {
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) return value;
  return parsed.toLocaleTimeString("en-US", {
    hour: "numeric",
    minute: "2-digit",
  });
};

const MessageBubble: Component<{ message: Message }> = (props) => {
  const isMine = () => props.message.role === "user";

  return (
    <li class="flex" classList={{ "justify-end": isMine() }}>
      <div
        class="max-w-[85%] rounded-2xl px-4 py-3 shadow-sm shadow-amber-900/5"
        classList={{
          "bg-stone-800 text-white": isMine(),
          "bg-white/90 border border-amber-100/80 text-stone-700": !isMine(),
        }}
      >
        <p class="text-sm whitespace-pre-wrap break-words">
          {props.message.content}
        </p>
        <A
          href={`/me/messages/${props.message.id}`}
          class="mt-1 block text-[11px] opacity-60 hover:opacity-100"
          aria-label="Message details"
        >
          {formatTime(props.message.created_at)}
        </A>
      </div>
    </li>
  );
};

export default MessageBubble;
