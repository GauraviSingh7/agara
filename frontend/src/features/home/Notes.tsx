import { type FormEvent, useState } from "react";
import { HttpError } from "../../voice/http";
import { useWords } from "../../voice/words";
import { addedOn } from "../board/dates";
import { forgetMemory, writeNote } from "../chat/api";
import type { Friend, Note } from "./data";

interface NotesProps {
  notes: Note[];
  /** Who a note can be about: the people in your circle. */
  people: Friend[];
  /** Something was written or removed, so the page asks again. */
  onChanged: () => void | Promise<void>;
}

const TONES = ["rust", "blue", "ink"] as const;

/** The same colour for the same person every time, as the letters in the phonebook are. */
const toneOf = (name: string) =>
  TONES[[...name].reduce((sum, letter) => sum + letter.charCodeAt(0), 0) % TONES.length] ?? "ink";

/**
 * Small things to remember about people, written by you: one line to write, and the latest few below it,
 * each with whom it is about. All of them are in Memories, in the bar above. A note you write is kept as
 * the agent keeps what it is told, and can be removed here.
 */
export function Notes({ notes, people, onChanged }: NotesProps) {
  const { home: words, locale } = useWords();
  const [text, setText] = useState("");
  const [about, setAbout] = useState("");
  const [isBusy, setIsBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  /** Samples that were removed. They were never kept, so this is only for as long as the page is open. */
  const [gone, setGone] = useState<Set<string>>(new Set());
  const shown = notes.filter((note) => !gone.has(note.id));
  // The one chosen, or the first when nobody has been chosen yet.
  const who = people.some((person) => person.id === about) ? about : (people[0]?.id ?? "");
  const names = new Map(people.map((person) => [person.id, person.name]));

  async function write(event: FormEvent) {
    event.preventDefault();
    const said = text.trim();
    if (!said || !who || isBusy) return;
    setIsBusy(true);
    setProblem(null);
    try {
      await writeNote(who, said);
      setText("");
      await onChanged();
    } catch (error) {
      setProblem((error instanceof HttpError && error.message) || words.noteFailed);
    } finally {
      setIsBusy(false);
    }
  }

  async function remove(note: Note) {
    setProblem(null);
    if (!note.canForget) {
      setGone((before) => new Set(before).add(note.id));
      return;
    }
    try {
      await forgetMemory(note.id);
      await onChanged();
    } catch {
      setProblem(words.noteFailed);
    }
  }

  return (
    <section className="notes" aria-labelledby="notes-title">
      <header className="notes__head">
        <h2 id="notes-title" className="title">
          {words.notes}
        </h2>
        <p className="note">{words.noteLede}</p>
      </header>

      {people.length > 0 ? (
        // One line to write on, as the other forms are: whom it is about at its start, as a letter, and the
        // button at its end.
        <form className="notes__write" onSubmit={(event) => void write(event)}>
          <span className="notes__who">
            <span className={`notes__initial notes__initial--${toneOf(names.get(who) ?? "")}`} aria-hidden="true">
              {(names.get(who) ?? "").slice(0, 1)}
            </span>
            <select aria-label={words.noteWho} value={who} onChange={(event) => setAbout(event.target.value)}>
              {people.map((person) => (
                <option key={person.id} value={person.id}>
                  {person.name}
                </option>
              ))}
            </select>
          </span>
          <input
            aria-label={words.noteWrite}
            value={text}
            maxLength={200}
            placeholder={words.notePlaceholder}
            onChange={(event) => setText(event.target.value)}
          />
          <button type="submit" className="notes__action" disabled={!text.trim() || isBusy}>
            {words.noteAdd}
          </button>
        </form>
      ) : (
        <p className="note">{words.noteNobody}</p>
      )}
      {problem && (
        <p className="note note--problem" role="alert">
          {problem}
        </p>
      )}

      {shown.length === 0 ? (
        <p className="notes__empty">{words.noteEmpty}</p>
      ) : (
        <ul className="notes__list">
          {shown.map((note) => {
            const when = note.at ? addedOn(note.at, locale) : "";
            return (
              <li key={note.id} className="notes__item">
                <span className={`notes__initial notes__initial--${toneOf(note.about)}`} aria-hidden="true">
                  {note.about.slice(0, 1)}
                </span>
                <span className="notes__body">
                  <span className="notes__title">{note.title}</span>
                  <span className="notes__meta">
                    {[words.noteAbout(note.about), when].filter(Boolean).join(" · ")}
                  </span>
                </span>
                <button
                  type="button"
                  className="notes__action"
                  aria-label={`${words.noteRemove}: ${note.title}`}
                  onClick={() => void remove(note)}
                >
                  {words.noteRemove}
                </button>
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
