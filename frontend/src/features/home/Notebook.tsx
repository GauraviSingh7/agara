import { useState } from "react";
import { useWords } from "../../voice/words";
import type { Note, Reminder, Suggestion } from "./data";

interface NotebookProps {
  agentName: string;
  reminders: Reminder[];
  suggestions: Suggestion[];
  notes: Note[];
}

/** Reminders, what the agent suggests, and what it has noted down. */
export function Notebook({ agentName, reminders, suggestions, notes }: NotebookProps) {
  const words = useWords().home;
  const [kept, setKept] = useState(reminders);
  const [done, setDone] = useState<ReadonlySet<string>>(new Set());
  const [open, setOpen] = useState(suggestions);

  const waiting = kept.filter((reminder) => !done.has(reminder.id));
  const toggle = (id: string) =>
    setDone((before) => {
      const after = new Set(before);
      if (!after.delete(id)) after.add(id);
      return after;
    });

  return (
    <div className="notebook">
      <section aria-labelledby="reminders-title">
        <h2 id="reminders-title" className="eyebrow">
          {words.reminders}
        </h2>
        <p className="notebook__summary" role="status">
          {words.remindersWaiting(waiting.length)}
        </p>
        <ul className="rows">
          {kept.map((reminder) => (
            <li key={reminder.id} className="row">
              <label className="check">
                <input
                  type="checkbox"
                  checked={done.has(reminder.id)}
                  onChange={() => toggle(reminder.id)}
                />
                <span className={done.has(reminder.id) ? "row__done" : undefined}>
                  <span className="row__title">{reminder.title}</span>
                  <span className="note">{reminder.when}</span>
                </span>
                <span className="sr-only">{words.markDone(reminder.title)}</span>
              </label>
            </li>
          ))}
        </ul>
      </section>

      {open.length > 0 && (
        <section aria-labelledby="suggests-title">
          <h2 id="suggests-title" className="eyebrow">
            {words.suggests(agentName)}
          </h2>
          <ul className="rows">
            {open.map((suggestion) => (
              <li key={suggestion.id} className="row row--split">
                <span>
                  <span className="row__title">{suggestion.title}</span>
                  <span className="note">{suggestion.hint}</span>
                </span>
                <span className="row__actions">
                  <button
                    type="button"
                    className="icon-button"
                    aria-label={words.accept}
                    onClick={() => {
                      setKept((before) => [
                        ...before,
                        { id: suggestion.id, title: suggestion.title, when: suggestion.hint },
                      ]);
                      setOpen((before) => before.filter((other) => other.id !== suggestion.id));
                    }}
                  >
                    +
                  </button>
                  <button
                    type="button"
                    className="icon-button"
                    aria-label={words.dismiss}
                    onClick={() =>
                      setOpen((before) => before.filter((other) => other.id !== suggestion.id))
                    }
                  >
                    ×
                  </button>
                </span>
              </li>
            ))}
          </ul>
        </section>
      )}

      <section aria-labelledby="notes-title">
        <h2 id="notes-title" className="eyebrow">
          {words.notes}
        </h2>
        <ul className="rows">
          {notes.map((note) => (
            <li key={note.id} className="row">
              <span className="row__title">{note.title}</span>
              <span className="note">{note.about}</span>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
