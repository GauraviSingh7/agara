import { useEffect, useRef, useState, type ReactNode } from "react";
import "../thoughts/thoughts.css";
import "./chat.css";
import { Player } from "../../voice/Player";
import { useWords } from "../../voice/words";
import { AgentCard } from "./AgentCard";
import { getMessage, type Message } from "./api";
import { onOpen, takeAsked } from "./opened";
import { Composer } from "./Composer";
import { timeOf } from "./time";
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
  /** Who the examples can name. The made-up people of the demo, unless it is told. */
  people?: string[];
  /** Something in the chat is new or changed, such as a call that is agreed. */
  onNews?: () => void;
}

// Pixels left above an answer, so that it does not touch the edge.
const ROOM_ABOVE = 16;
// How long a card the bell opened stays marked.
const FOUND_FOR_MS = 2400;
const DEMO_NAMES = ["Riya", "Dadi"];

/** The chat with your agent. It fills the space it is given, and keeps the message box in reach. */
export function ChatScreen({ title, corner, draft, people = DEMO_NAMES, onNews }: ChatScreenProps) {
  const allWords = useWords();
  const words = allWords.chat;
  const chat = useChat();
  const [line, setLine] = useState("");
  const scroller = useRef<HTMLDivElement>(null);
  const list = useRef<HTMLOListElement>(null);
  const input = useRef<HTMLTextAreaElement>(null);
  const count = chat.messages?.length;
  const lastId = chat.messages?.at(-1)?.id;
  const lastSeen = useRef<string | undefined>(undefined);
  // A card the bell asked for, and the one marked a moment ago.
  const [asked, setAsked] = useState<string | null>(takeAsked);
  const [found, setFound] = useState<string | null>(null);

  useEffect(() => onOpen(setAsked), []);

  useEffect(() => {
    if (!asked || !chat.messages) return;
    const cards = Array.from(list.current?.children ?? []) as HTMLElement[];
    const card = cards.find((one) => one.dataset.message === asked);
    const box = scroller.current;
    // One that is no longer shown, as a later card took its place, leaves the chat as it was.
    if (card && box) {
      box.scrollTop = card.offsetTop - box.offsetTop - ROOM_ABOVE;
      // They asked for this card, so the page goes to the chat too, which may be further down.
      box.scrollIntoView?.({ block: "center" });
      setFound(asked);
    }
    setAsked(null);
  }, [asked, chat.messages]);

  useEffect(() => {
    if (!found) return;
    const timer = setTimeout(() => setFound(null), FOUND_FOR_MS);
    return () => clearTimeout(timer);
  }, [found]);

  // Keep the newest message in view by moving the chat's own scroller. scrollIntoView would also move
  // the page, which is not wanted when the chat sits among other things. An answer that is taller
  // than the chat starts at its top, so nobody meets "Yes" before the times above it.
  useEffect(() => {
    const box = scroller.current;
    if (!box) return;
    const messages = chat.messages ?? [];
    const isNew = lastId !== lastSeen.current;
    const seen = messages.findIndex((message) => message.id === lastSeen.current);
    lastSeen.current = lastId;
    if (chat.sending || !isNew) {
      box.scrollTop = box.scrollHeight;
      return;
    }
    // The first answer that was not here before, or only the last message when the chat opens.
    const from = seen < 0 ? messages.length - 1 : seen + 1;
    const place = messages.findIndex((message, index) => index >= from && message.author === "agent");
    const card = list.current?.children[place];
    box.scrollTop =
      card instanceof HTMLElement ? card.offsetTop - box.offsetTop - ROOM_ABOVE : box.scrollHeight;
    // Only when something was added. A card that changes in place should not move the chat.
  }, [lastId, chat.sending]);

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
        <span className="chat__avatar chat__avatar--big" aria-hidden="true">
          {initialOf(title ?? words.title)}
        </span>
        <div className="chat__who">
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
        {count === 0 && !chat.sending && <Hello people={people} onExample={setLine} />}

        <ol ref={list} className="chat__list" role="log">
          {onePerRequest(chat.messages)?.map((message, place, all) => (
            <li
              key={message.id}
              data-message={message.id}
              // Only the first of a run from one side has the point of the bubble, as in a chat app.
              className={`chat__message chat__message--${message.author}${
                all[place - 1]?.author === message.author ? " chat__message--run" : ""
              }${message.id === found ? " chat__message--found" : ""}`}
            >
              {message.author === "me" ? (
                <Mine message={message} />
              ) : (
                <>
                  <span className="chat__avatar" aria-hidden="true">
                    {initialOf(title ?? words.title)}
                  </span>
                  <AgentCard
                    message={message}
                    isSettledLater={false}
                    onChanged={chat.reload}
                    onDraft={(text) => {
                      setLine(text);
                      input.current?.focus();
                    }}
                  />
                </>
              )}
            </li>
          ))}
          {chat.sending && (
            <li
              className={`chat__message chat__message--me${
                chat.messages?.at(-1)?.author === "me" ? " chat__message--run" : ""
              }`}
            >
              <p className="bubble">{chat.sending}</p>
            </li>
          )}
        </ol>
        {chat.sending && (
          <p className="chat__typing" role="status">
            <span className="chat__dots" aria-hidden="true">
              <span />
              <span />
              <span />
            </span>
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

function Hello({ people, onExample }: { people: string[]; onExample: (line: string) => void }) {
  const words = useWords().chat;
  const [first, second = first] = people;
  const examples = [
    ...(first && second ? words.examplesWith(first, second) : []),
    ...words.examplesAlone,
  ];
  return (
    <section className="chat__hello">
      <p className="title">{words.hello}</p>
      <p className="note">{words.helloBody}</p>
      <div className="chat__examples">
        {examples.map((example) => (
          <button key={example} type="button" className="chip" onClick={() => onExample(example)}>
            {example}
          </button>
        ))}
      </div>
    </section>
  );
}

function Mine({ message }: { message: Message }) {
  const { chat: words, locale } = useWords();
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
      <time className="bubble__time" dateTime={message.created_at}>
        {timeOf(message.created_at, locale)}
      </time>
    </div>
  );
}

/**
 * A request that is asked again, with new times after none suited, adds a card each time. Only the last
 * of them is shown, on both sides, so it stands once however many times the agent had to ask.
 */
function onePerRequest(messages: Message[] | null): Message[] | null {
  return messages && messages.filter((message, place) => !isSettledLater(message, messages.slice(place + 1)));
}

/** The same request comes up again, and then the earlier card is only noise. */
function isSettledLater(message: Message, later: Message[]): boolean {
  const card = message.card;
  if (card?.kind !== "moment") return false;
  return later.some(
    (other) => other.card?.kind === "moment" && other.card.moment_id === card.moment_id,
  );
}

/** The first letter of the agent's name, for its little picture. */
const initialOf = (name: string): string => [...name.trim()][0]?.toUpperCase() ?? "";
