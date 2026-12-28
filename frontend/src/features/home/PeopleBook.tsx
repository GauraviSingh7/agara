import { useEffect, useMemo, useRef, useState, type KeyboardEvent } from "react";
import { Link } from "react-router-dom";
import { useWords } from "../../voice/words";
import { dayOf } from "../../voice/when";
import { startImport } from "../circle/ImportContacts";
import { useCircleWords } from "../circle/words";
import { useLinkWords } from "../linking/words";
import { Nearby } from "../nearby/Nearby";
import type { Friend } from "./data";

const TONES = ["rust", "blue", "ink"] as const;

interface PeopleBookProps {
  name: string;
  friends: Friend[];
  onSchedule: (friend: Friend) => void;
  onRemind: (friend: Friend) => void;
}

const partOfDay = (hour: number) => (hour < 12 ? "morning" : hour < 17 ? "afternoon" : "evening");

/** The letter an entry is filed under: its first letter, without accents, or # for anything else. */
const letterOf = (name: string): string => {
  const first = name.normalize("NFD").replace(/\p{M}/gu, "").charAt(0).toUpperCase();
  return /\p{L}/u.test(first) ? first : "#";
};

/**
 * Who would you like to talk to: one person in focus, and everyone in your circle in an address book
 * beside them, filed A to Z, with an index down the side.
 */
export function PeopleBook({ name, friends, onSchedule, onRemind }: PeopleBookProps) {
  const words = useWords();
  const linking = useLinkWords();
  const book = useRef<HTMLDivElement>(null);
  // Filed the way an address book is, whatever order the server sent them in.
  const entries = useMemo(
    () => [...friends].sort((a, b) => a.name.localeCompare(b.name, words.locale)),
    [friends, words.locale],
  );
  const soonest = entries.findIndex((friend) => friend.nextCall);
  const [selected, setSelected] = useState(Math.max(0, soonest));
  // The list can get shorter while it is open.
  const place = Math.min(selected, entries.length - 1);
  const friend = entries[place];
  const letters = [...new Set(entries.map((entry) => letterOf(entry.name)))];

  // Keep the chosen entry in view inside the book, without moving the page. Each row sits in its own
  // wrapper, so it is the wrapper that is measured against the list.
  useEffect(() => {
    const list = book.current;
    const entry = list?.querySelectorAll<HTMLElement>("[role=radio]")[place]?.parentElement;
    if (!list || !entry) return;
    if (entry.offsetTop < list.scrollTop) list.scrollTop = entry.offsetTop;
    else if (entry.offsetTop + entry.offsetHeight > list.scrollTop + list.clientHeight) {
      list.scrollTop = entry.offsetTop + entry.offsetHeight - list.clientHeight;
    }
  }, [place]);

  const move = (to: number) => {
    const next = (to + entries.length) % entries.length;
    setSelected(next);
    book.current?.querySelectorAll<HTMLElement>("[role=radio]")[next]?.focus();
  };

  const onKeyDown = (event: KeyboardEvent) => {
    if (event.key === "ArrowDown" || event.key === "ArrowRight") move(place + 1);
    else if (event.key === "ArrowUp" || event.key === "ArrowLeft") move(place - 1);
    else return;
    event.preventDefault();
  };

  const status = (entry: Friend) =>
    entry.nextCall
      ? (entry.isMeeting ? words.home.meet.on : words.home.callOn)(dayOf(entry.nextCall, words.locale))
      : null;

  return (
    <section className={`people${friend ? "" : " people--empty"}`} aria-labelledby="people-title">
      <div className="people__heading settle">
        <p className="eyebrow">{words.home.greeting(partOfDay(new Date().getHours()), name)}</p>
        <h1 id="people-title" className="display">
          {words.chat.hello}
        </h1>
      </div>

      {friend ? (
        <>
          <div className="people__focus" aria-live="polite">
            <div className="people__portrait">
              <div className={`avatar avatar--${TONES[place % TONES.length]}`} aria-hidden="true">
                <span>{friend.name.slice(0, 1)}</span>
              </div>
              {/* Changing them is on their portrait, as a pencil, for the ones you added yourself. */}
              {friend.canEdit && (
                <Link
                  to={`/people/${friend.id}`}
                  className="people__edit"
                  aria-label={words.home.editPerson(friend.name)}
                  title={words.home.editPerson(friend.name)}
                >
                  <PencilIcon />
                </Link>
              )}
            </div>
            <p className="people__name">{friend.name}</p>
            <p className="note">{status(friend) ?? words.home.noCall}</p>
            <div className="people__actions">
              <button
                type="button"
                className="button button--main button--inline"
                onClick={() => onSchedule(friend)}
              >
                {words.home.scheduleCall}
              </button>
              <button
                type="button"
                className="button button--quiet button--inline"
                onClick={() => onRemind(friend)}
              >
                {words.home.addReminder}
              </button>
            </div>
            {/* Keyed, so what was opened or said for one person never shows under another. */}
            {friend.hasApp && <Nearby key={friend.id} personId={friend.id} name={friend.name} />}
            {friend.canEdit && !friend.hasApp && (
              <div className="people__more">
                <Link to={`/people/${friend.id}#link`}>{linking.linkWith(friend.name)}</Link>
              </div>
            )}
          </div>

          <div className="book">
            <header className="book__head haze haze--day" aria-hidden="true">
              <div>
                <p className="eyebrow">{words.home.people}</p>
                <p className="book__note">{words.home.bookNote}</p>
              </div>
              <span className="book__count">{entries.length}</span>
            </header>
            <div className="book__leaves">
              <div className="book__page">
                <div
                  ref={book}
                  className="book__pages"
                  role="radiogroup"
                  aria-label={words.home.people}
                  onKeyDown={onKeyDown}
                >
                  {entries.map((entry, index) => {
                    const letter = letterOf(entry.name);
                    const isFirstOfLetter =
                      index === 0 || letterOf(entries[index - 1]?.name ?? "") !== letter;
                    return (
                      <div key={entry.id} className="book__entry">
                        {isFirstOfLetter && (
                          <span className="book__letter" aria-hidden="true">
                            {letter}
                          </span>
                        )}
                        <button
                          type="button"
                          role="radio"
                          aria-checked={index === place}
                          aria-label={entry.name}
                          tabIndex={index === place ? 0 : -1}
                          className="contact"
                          onClick={() => setSelected(index)}
                        >
                          <span
                            className={`contact__initial contact__initial--${TONES[index % TONES.length]}`}
                            aria-hidden="true"
                          >
                            {entry.name.slice(0, 1)}
                          </span>
                          <span className="contact__who" aria-hidden="true">
                            <span className="contact__name">{entry.name}</span>
                            {status(entry) && <span className="contact__status">{status(entry)}</span>}
                          </span>
                          <Handset />
                        </button>
                      </div>
                    );
                  })}
                </div>
              </div>
              <ol className="book__index" aria-hidden="true">
                {letters.map((letter) => (
                  <li key={letter}>
                    <button
                      type="button"
                      tabIndex={-1}
                      onClick={() =>
                        setSelected(entries.findIndex((entry) => letterOf(entry.name) === letter))
                      }
                    >
                      {letter}
                    </button>
                  </li>
                ))}
              </ol>
            </div>
            <AddPeople inBook />
          </div>
        </>
      ) : (
        <div className="people__focus">
          <p className="lede">{words.home.nobodyYet}</p>
          <AddPeople isFirst />
        </div>
      )}
    </section>
  );
}

/** A pencil, drawn with a line as the other small pictures are. */
function PencilIcon() {
  return (
    <svg className="people__pencil" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinejoin="round" strokeLinecap="round" aria-hidden="true">
      <path d="M4 20l1-4.2L16.6 4.2a2 2 0 0 1 2.8 0l.4.4a2 2 0 0 1 0 2.8L8.2 19 4 20Zm10-14.4 4.4 4.4" />
    </svg>
  );
}

/** A telephone handset, drawn small, at the end of each entry. */
function Handset() {
  return (
    <svg className="contact__handset" viewBox="0 0 24 24" aria-hidden="true">
      <path d="M6.6 10.8a15 15 0 0 0 6.6 6.6l2.2-2.2a1 1 0 0 1 1-.25 11.4 11.4 0 0 0 3.6.57 1 1 0 0 1 1 1V20a1 1 0 0 1-1 1A17 17 0 0 1 3 4a1 1 0 0 1 1-1h3.5a1 1 0 0 1 1 1c0 1.25.2 2.45.57 3.6a1 1 0 0 1-.25 1z" />
    </svg>
  );
}

/**
 * Adding people, set apart from calling them: by hand, or ticked from your Google Contacts. At the foot
 * of the book (`inBook`) it is the book's main act, two buttons the width of the list.
 */
function AddPeople({ isFirst = false, inBook = false }: { isFirst?: boolean; inBook?: boolean }) {
  const words = useWords().home;
  const circle = useCircleWords();
  const [hasFailed, setHasFailed] = useState(false);
  return (
    <div
      className={`people__add${isFirst ? " people__add--first" : ""}${inBook ? " people__add--book" : ""}`}
      role="group"
      aria-label={words.addToPeople}
    >
      {!isFirst && !inBook && <p className="eyebrow people__add-title">{words.addToPeople}</p>}
      <div className="people__add-buttons">
        <Link to="/people/new" className={`button ${isFirst ? "button--main" : "button--quiet"} button--inline`}>
          {inBook && (
            <span className="people__plus" aria-hidden="true">
              +
            </span>
          )}{" "}
          {words.addSomeone}
        </Link>
        <button
          type="button"
          className="button button--quiet button--inline people__google"
          aria-label={circle.importStart}
          onClick={() => {
            setHasFailed(false);
            startImport().catch(() => setHasFailed(true));
          }}
        >
          <GoogleMark />
          {inBook || isFirst ? (
            <span className="people__google-label">
              <span>{circle.importLead}</span>
              <span>{circle.importSource}</span>
            </span>
          ) : (
            circle.importStart
          )}
        </button>
      </div>
      {hasFailed && (
        <p className="note note--problem" role="alert">
          {circle.importFailed}
        </p>
      )}
    </div>
  );
}

/** Google's "G", so the button says at a glance where the people come from. */
const GoogleMark = () => (
  <svg className="people__google-mark" viewBox="0 0 24 24" aria-hidden="true">
    <path fill="#4285F4" d="M23.5 12.3c0-.8-.1-1.6-.2-2.3H12v4.4h6.5a5.6 5.6 0 0 1-2.4 3.6v3h3.9c2.2-2.1 3.5-5.1 3.5-8.7z" />
    <path fill="#34A853" d="M12 24c3.2 0 6-1.1 7.9-2.9l-3.9-3a7.2 7.2 0 0 1-10.8-3.8H1.2v3.1A12 12 0 0 0 12 24z" />
    <path fill="#FBBC05" d="M5.2 14.3a7.2 7.2 0 0 1 0-4.6V6.6h-4a12 12 0 0 0 0 10.8l4-3.1z" />
    <path fill="#EA4335" d="M12 4.8c1.8 0 3.4.6 4.6 1.8l3.4-3.4A12 12 0 0 0 1.2 6.6l4 3.1A7.2 7.2 0 0 1 12 4.8z" />
  </svg>
);
