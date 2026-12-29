import { useEffect, useLayoutEffect, useRef, useState, type CSSProperties } from "react";
import { whenOf } from "../../voice/when";
import { useWords } from "../../voice/words";
import type { TheirItem } from "../board/api";
import { addedOn } from "../board/dates";
import { useBoardWords } from "../board/words";
import type { MemoryFile } from "./data";

/** A bundle of envelopes, one per person. Pick one and its note slides out, ready to read. */
export function Archive({
  files,
  onForget,
}: {
  files: MemoryFile[];
  /** Tell the agent to forget a memory it really keeps. Only those files get the button. */
  onForget?: (id: string) => Promise<void>;
}) {
  const words = useWords().home;
  const stack = useRoomForNotes(files.map((file) => file.id).join());
  const [openId, setOpenId] = useState<string | undefined>(files[0]?.id);

  return (
    <section className="archive" aria-labelledby="archive-title">
      <header className="archive__head">
        <h1 id="archive-title" className="title">
          {words.memories}
        </h1>
        <p className="note">{words.memoriesBody}</p>
      </header>

      <div ref={stack} className="bundle">
        <ul className="envelopes">
          {files.map((file, index) => {
            const isOpen = file.id === openId;
            return (
              <li
                key={file.id}
                className={`envelope${isOpen ? " is-open" : ""}`}
                style={{ "--width": `${80 + index * 2.4}%` } as CSSProperties}
              >
                <button
                  type="button"
                  className="envelope__tab"
                  aria-pressed={isOpen}
                  aria-label={words.open(file.label)}
                  onClick={() => setOpenId(isOpen ? undefined : file.id)}
                >
                  <span aria-hidden="true">{file.label}</span>
                </button>
                <div className="envelope__pocket">
                  <Note
                    file={file}
                    heading={words.record(index + 1, files.length)}
                    isOpen={isOpen}
                    onForget={file.canForget || file.told ? onForget : undefined}
                  />
                </div>
                <div className="envelope__front" aria-hidden="true" />
              </li>
            );
          })}
        </ul>
        <p className="bundle__base">
          {words.memories} / {words.files(files.length)}
        </p>
      </div>
    </section>
  );
}

/** Between the title and the highest note. */
const GAP = 24;
const LEAST_ROOM = 280;

/** Keeps enough room above the stack for any of the notes, before one is opened. */
function useRoomForNotes(ids: string) {
  const ref = useRef<HTMLDivElement>(null);
  useLayoutEffect(() => {
    const bundle = ref.current;
    if (!bundle || typeof ResizeObserver === "undefined") return;
    const notes = [...bundle.querySelectorAll<HTMLElement>(".note-card")];
    const measure = () => {
      // An envelope lower in the stack has those above it to rise past, and needs less.
      const needed = notes.map((note) => {
        const envelope = note.closest<HTMLElement>(".envelope")!;
        const first = bundle.querySelector<HTMLElement>(".envelope")!;
        return note.offsetHeight - (envelope.offsetTop - first.offsetTop) + GAP;
      });
      bundle.style.setProperty("--room", `${Math.max(LEAST_ROOM, ...needed)}px`);
    };
    measure();
    const watcher = new ResizeObserver(measure);
    notes.forEach((note) => watcher.observe(note));
    return () => watcher.disconnect();
  }, [ids]);
  return ref;
}

/** The card inside an envelope. Only an open one is read out, and only it types itself. */
function Note({
  file,
  heading,
  isOpen,
  onForget,
}: {
  file: MemoryFile;
  heading: string;
  isOpen: boolean;
  onForget?: (id: string) => Promise<void>;
}) {
  const chatWords = useWords().chat;
  const forget = chatWords.memory;
  const [hasFailed, setHasFailed] = useState(false);
  const isReal = Boolean(file.told || file.wrote || file.board || file.next);
  const typed = useTyped(file.text, isOpen && !isReal);

  const forgetOne = (id: string) => {
    setHasFailed(false);
    onForget?.(id).catch(() => setHasFailed(true));
  };

  return (
    <article className="note-card" aria-hidden={!isOpen} inert={!isOpen}>
      <div className="note-card__top">
        <p className="note-card__head">{heading}</p>
        {!isReal && onForget && file.canForget && (
          <button
            type="button"
            className="note-card__forget"
            aria-label={forget.forgetThis(file.text)}
            onClick={() => forgetOne(file.id)}
          >
            {forget.forget}
          </button>
        )}
      </div>
      {isReal ? (
        <FileParts file={file} canForget={Boolean(onForget)} onForget={forgetOne} />
      ) : (
        <>
          <p className="note-card__text" aria-hidden="true">
            {typed}
            {isOpen && <span className="note-card__caret" />}
          </p>
          {isOpen && <p className="sr-only">{file.text}</p>}
        </>
      )}
      {hasFailed && (
        <p className="note-card__problem" role="alert">
          {chatWords.failed}
        </p>
      )}
    </article>
  );
}

/** A person's file: what you told your agent, what they put on their board, and when you next talk. */
function FileParts({
  file,
  canForget,
  onForget,
}: {
  file: MemoryFile;
  canForget: boolean;
  onForget: (id: string) => void;
}) {
  const words = useWords();
  const forget = words.chat.memory;
  const told = file.told ?? [];
  const wrote = file.wrote ?? [];
  const board = file.board ?? [];
  const parts = [
    { title: words.home.memoryWrote, lines: wrote },
    { title: words.home.memoryTold, lines: told },
  ];
  return (
    <div className="note-card__parts">
      {parts
        .filter((part) => part.lines.length > 0)
        .map((part) => (
          <section key={part.title} className="note-card__part">
            <h3 className="note-card__subhead">{part.title}</h3>
            <ul className="note-card__list">
              {part.lines.map((one) => (
                <li key={one.id} className="note-card__line">
                  <span>{one.text}</span>
                  {canForget && (
                    <button
                      type="button"
                      className="note-card__forget"
                      aria-label={forget.forgetThis(one.text)}
                      onClick={() => onForget(one.id)}
                    >
                      {forget.forget}
                    </button>
                  )}
                </li>
              ))}
            </ul>
          </section>
        ))}
      {board.length > 0 && (
        <section className="note-card__part">
          <h3 className="note-card__subhead">{words.home.memoryBoard(file.label)}</h3>
          <ul className="note-card__list">
            {board.map((item) => (
              <BoardLine key={item.id} item={item} />
            ))}
          </ul>
        </section>
      )}
      {file.next && (
        <section className="note-card__part">
          <p className="note-card__line">
            {(file.next.isMeeting ? words.home.memoryNextMeeting : words.home.memoryNext)(
              whenOf(file.next.at, words.locale),
            )}
          </p>
        </section>
      )}
    </div>
  );
}

/** One thing they put on their board: what it is, how they rated it, and who it is for. */
function BoardLine({ item }: { item: TheirItem }) {
  const words = useBoardWords();
  const { locale } = useWords();
  const isDone = item.state === "done";
  const stars = isDone && item.rating ? "★".repeat(item.rating) + "☆".repeat(5 - item.rating) : "";
  const added = addedOn(item.created_at, locale);
  return (
    <li className="note-card__line note-card__line--board">
      <span>{(isDone ? words.memoryDid : words.memoryWant)[item.kind](item.title)}</span>
      {(stars || item.dedicated_to || added) && (
        <span className="note-card__meta">
          {[stars, item.dedicated_to && words.forName(item.dedicated_to), added].filter(Boolean).join(" · ")}
        </span>
      )}
      {isDone && item.review && <span className="note-card__meta">“{item.review}”</span>}
    </li>
  );
}

/** Reveals text a few letters at a time once opened. Less motion means all of it at once. */
function useTyped(text: string, isOn: boolean): string {
  const [count, setCount] = useState(text.length);
  useEffect(() => {
    if (!isOn || window.matchMedia?.("(prefers-reduced-motion: reduce)").matches) {
      setCount(text.length);
      return;
    }
    setCount(0);
    const timer = window.setInterval(() => {
      setCount((before) => {
        if (before >= text.length) {
          window.clearInterval(timer);
          return before;
        }
        return before + 2;
      });
    }, 22);
    return () => window.clearInterval(timer);
  }, [text, isOn]);
  return text.slice(0, count);
}
