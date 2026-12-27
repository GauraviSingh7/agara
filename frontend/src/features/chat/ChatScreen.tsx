import { useEffect, useRef, useState, type ReactNode } from "react";
import "../thoughts/thoughts.css";
import "./chat.css";
import { Player } from "../../voice/Player";
import { useWords } from "../../voice/words";
import { AgentCard } from "./AgentCard";
import { getMessage, type Message } from "./api";
import { Composer } from "./Composer";
import { useChat } from "./useChat";

/** Something to put in the message box, from outside the chat. A new `id` fills it again. */
export interface Draft {
  id: number;
  text: string;
}

interface ChatScreenProps {
  title?: string;
  corner?: ReactNode;
  draft?: Draft;
  /** One of their people, whose name the examples can use. */
  person?: string;
  /** Something in the chat is new or changed, such as a call that is agreed. */
  onNews?: () => void;
}

/** The chat with your agent. It fills the space it is given, and keeps the message box in reach. */
export function ChatScreen({ title, corner, draft, person, onNews }: ChatScreenProps) {
  const allWords = useWords();
  const words = allWords.chat;
  const chat = useChat();
  const [line, setLine] = useState("");
  const scroller = useRef<HTMLDivElement>(null);
  const input = useRef<HTMLTextAreaElement>(null);
  const count = chat.messages?.length;

  // Keep the newest message in view by moving the chat's own scroller. scrollIntoView would also move
  // the page, which is not wanted when the chat sits among other things. A message taller than the
  // chat, such as a plan with its times and its words, is shown from its top: from its bottom, the
  // times would be scrolled past on the way to the buttons.
  useEffect(() => {
    const list = scroller.current;
    if (!list) return;
    const newest = list.querySelector<HTMLElement>(".chat__list > li:last-child");
    const isTall = newest !== null && newest.offsetHeight > list.clientHeight;
    list.scrollTop =
      newest && isTall
        ? newest.getBoundingClientRect().top - list.getBoundingClientRect().top + list.scrollTop
        : list.scrollHeight;
  }, [count, chat.sending]);

  useEffect(() => {
    if (chat.messages) onNews?.();
  }, [chat.messages, onNews]);

  useEffect(() => {
    if (!draft) return;
    setLine(draft.text);
    input.current?.focus();
  }, [draft]);

  return (
    <section className="chat" aria-label={title ?? words.title}>
      <header className="chat__head">
        <div>
          {title && <p className="eyebrow">{words.title}</p>}
          <h2 className="chat__title">{title ?? words.title}</h2>
        </div>
        {corner}
      </header>
      <div ref={scroller} className="chat__scroll">
        {chat.hasFailed && (
          <div className="stack" role="alert">
            <p className="note note--problem">{words.offline}</p>
            <button type="button" className="button button--quiet" onClick={() => void chat.reload()}>
              {allWords.guest.tryAgain}
            </button>
          </div>
        )}
        {count === 0 && !chat.sending && <Hello person={person ?? null} onExample={setLine} />}

        <ol className="chat__list" role="log">
          {chat.messages?.map((message, place, all) => (
            <li key={message.id} className={`chat__message chat__message--${message.author}`}>
              {message.author === "me" ? (
                <Mine message={message} />
              ) : (
                <AgentCard
                  message={message}
                  isSettledLater={isSettledLater(message, all.slice(place + 1))}
                  onChanged={chat.reload}
                  onDraft={(text) => {
                    setLine(text);
                    input.current?.focus();
                  }}
                />
              )}
            </li>
          ))}
          {chat.sending && (
            <li className="chat__message chat__message--me">
              <p className="bubble">{chat.sending}</p>
            </li>
          )}
        </ol>
        {chat.sending && (
          <p className="note chat__status" role="status">
            {words.thinking}
          </p>
        )}
        {chat.isKept && !chat.sending && (
          <p className="note chat__status" role="status">
            {words.kept}
          </p>
        )}
      </div>
      <Composer
        line={line}
        onLine={setLine}
        isBusy={chat.sending !== null}
        onSay={chat.say}
        inputRef={input}
      />
      <p className="note chat__privacy">{words.privacy}</p>
    </section>
  );
}

function Hello({ person, onExample }: { person: string | null; onExample: (line: string) => void }) {
  const words = useWords().chat;
  return (
    <section className="chat__hello">
      <p className="title">{words.hello}</p>
      <p className="note">{words.helloBody}</p>
      <div className="chat__examples">
        {words.examples(person).map((example) => (
          <button key={example} type="button" className="chip" onClick={() => onExample(example)}>
            {example}
          </button>
        ))}
      </div>
    </section>
  );
}

function Mine({ message }: { message: Message }) {
  const words = useWords().chat;
  // The chat reloads often, and a new link to the same note would cut off one that is playing.
  const [voice] = useState(message.voice_url);
  return (
    <div className="bubble">
      {voice && (
        <Player
          src={voice}
          label={words.yourNote}
          durationMs={message.duration_ms}
          look="quiet"
          renew={async () => (await getMessage(message.id)).voice_url}
        />
      )}
      {message.words && <p>{message.words}</p>}
    </div>
  );
}

/** The same request comes up again once it is settled, and then the first card can be short. */
function isSettledLater(message: Message, later: Message[]): boolean {
  const card = message.card;
  if (card?.kind !== "moment") return false;
  return later.some(
    (other) => other.card?.kind === "moment" && other.card.moment_id === card.moment_id,
  );
}
