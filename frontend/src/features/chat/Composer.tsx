import { useLayoutEffect, useRef, useState, type Dispatch, type Ref, type SetStateAction } from "react";
import { HttpError } from "../../voice/http";
import { Recorder } from "../../voice/Recorder";
import { useWords } from "../../voice/words";
import type { Chat } from "./useChat";

interface ComposerProps {
  line: string;
  onLine: Dispatch<SetStateAction<string>>;
  isBusy: boolean;
  onSay: Chat["say"];
  inputRef?: Ref<HTMLTextAreaElement>;
}

/** Type it, or say it. */
export function Composer({ line, onLine, isBusy, onSay, inputRef }: ComposerProps) {
  const words = useWords();
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  const form = useRef<HTMLFormElement>(null);

  async function say(fields: Record<string, string>, shown: string, file?: Blob) {
    setProblem(null);
    // It is in the chat from now on, so the box is free for the next thing.
    if (!file) onLine("");
    try {
      await onSay(fields, shown, file);
      setIsSpeaking(false);
    } catch (error) {
      // Nobody should have to write it again. What they wrote since then stays.
      if (!file) onLine((now) => now || shown);
      setProblem((error instanceof HttpError && error.message) || words.chat.failed);
    }
  }

  return (
    <section className="composer">
      {problem && (
        <p className="note note--problem" role="alert">
          {problem}
        </p>
      )}
      {isSpeaking ? (
        <div className="composer__speaking">
          <Recorder
            sendLabel={isBusy ? words.chat.thinking : words.chat.send}
            isSending={isBusy}
            onSend={({ blob, durationMs }) =>
              void say({ duration_ms: String(durationMs) }, words.chat.yourNote, blob)
            }
          />
          <button
            type="button"
            className="button button--plain"
            disabled={isBusy}
            onClick={() => setIsSpeaking(false)}
          >
            {words.chat.type}
          </button>
        </div>
      ) : (
        <form
          ref={form}
          className="composer__line"
          onSubmit={(event) => {
            event.preventDefault();
            if (line.trim() && !isBusy) void say({ words: line }, line);
          }}
        >
          <Growing
            inputRef={inputRef}
            value={line}
            label={words.chat.message}
            placeholder={words.chat.placeholder}
            onChange={onLine}
            // Enter sends, as in WhatsApp; Shift+Enter starts a new line.
            onEnter={() => form.current?.requestSubmit()}
          />
          {/* One button in one place, as in WhatsApp: speak, or send what is written. */}
          {line.trim() ? (
            <button className="button button--warm composer__button" disabled={isBusy}>
              <SendIcon />
              <span>{words.chat.send}</span>
            </button>
          ) : (
            <button
              type="button"
              className="button button--warm composer__button composer__button--speak"
              disabled={isBusy}
              onClick={() => setIsSpeaking(true)}
            >
              <MicrophoneIcon />
              <span>{words.chat.speakShort}</span>
            </button>
          )}
        </form>
      )}
    </section>
  );
}

const MicrophoneIcon = () => (
  <svg className="composer__icon" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
    <rect x="8.5" y="2.5" width="7" height="12" rx="3.5" />
    <path d="M5 11a1 1 0 0 1 2 0 5 5 0 0 0 10 0 1 1 0 1 1 2 0 7 7 0 0 1-6 6.93V20h2.5a1 1 0 1 1 0 2h-7a1 1 0 1 1 0-2H11v-2.07A7 7 0 0 1 5 11Z" />
  </svg>
);

const SendIcon = () => (
  <svg className="composer__icon" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
    <path d="M3.4 20.4 21.5 12 3.4 3.6 3.4 10l12.1 2-12.1 2z" />
  </svg>
);

/** A message box that grows with what is written, up to a few lines, then scrolls. */
function Growing({
  inputRef,
  value,
  label,
  placeholder,
  onChange,
  onEnter,
}: {
  inputRef?: Ref<HTMLTextAreaElement>;
  value: string;
  label: string;
  placeholder: string;
  onChange: (value: string) => void;
  onEnter: () => void;
}) {
  const own = useRef<HTMLTextAreaElement | null>(null);
  // Where the browser can't size it to its content by itself, set its height to what it holds.
  useLayoutEffect(() => {
    const box = own.current;
    if (!box || (typeof CSS !== "undefined" && CSS.supports?.("field-sizing", "content"))) return;
    box.style.height = "auto";
    box.style.height = `${box.scrollHeight}px`;
  }, [value]);
  return (
    <textarea
      ref={(node) => {
        own.current = node;
        if (typeof inputRef === "function") inputRef(node);
        else if (inputRef) (inputRef as { current: HTMLTextAreaElement | null }).current = node;
      }}
      className="composer__input"
      aria-label={label}
      placeholder={placeholder}
      value={value}
      rows={1}
      maxLength={800}
      onChange={(event) => onChange(event.target.value)}
      onKeyDown={(event) => {
        if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
          event.preventDefault();
          onEnter();
        }
      }}
    />
  );
}
