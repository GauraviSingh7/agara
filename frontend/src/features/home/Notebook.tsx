import { useState } from "react";
import { useWords } from "../../voice/words";
import { whenOf } from "../../voice/when";
import { finishReminder, type Note, type Reminder, type Suggestion } from "./data";

interface NotebookProps {
  agentName: string;
  reminders: Reminder[];
  suggestions: Suggestion[];
  notes: Note[];
  onChanged: () => Promise<void>;
  /** They took up a suggestion. */
  onAccept?: (suggestion: Suggestion) => void;
}

/** Reminders, what the agent suggests, and what it has noted down. */
export function Notebook({ agentName, reminders, suggestions, notes, onChanged, onAccept }: NotebookProps) {
  const allWords = useWords();
  const words = allWords.home;
  // Ticked off here, and still on its way to the server.
  const [done, setDone] = useState<ReadonlySet<string>>(new Set());
  const [hasFailed, setHasFailed] = useState(false);
  const [open, setOpen] = useState(suggestions);

  const waiting = reminders.filter((reminder) => !done.has(reminder.id));
  const finish = async (id: string) => {
    setHasFailed(false);
    setDone((before) => new Set(before).add(id));
    try {
      await finishReminder(id);
      await onChanged();
    } catch {
      setHasFailed(true);
      setDone((before) => new Set([...before].filter((other) => other !== id)));
    }
  };

  return (
    <div className="notebook">
      <section aria-labelledby="reminders-title">
        <h2 id="reminders-title" className="eyebrow">
          {words.reminders}
        </h2>
        <p className="notebook__summary" role="status">
          {words.remindersWaiting(waiting.length)}
        </p>
        {hasFailed && (
          <p className="note note--problem" role="alert">
            {allWords.chat.failed}
          </p>
        )}
        <ul className="rows">
          {reminders.map((reminder) => (
            <li key={reminder.id} className="row">
              <label className="check">
                <input
                  type="checkbox"
                  checked={done.has(reminder.id)}
                  disabled={done.has(reminder.id)}
                  onChange={() => void finish(reminder.id)}
                />
                <span className={done.has(reminder.id) ? "row__done" : undefined}>
                  <span className="row__title">{reminder.title}</span>
                  <span className="note">
                    {reminder.at ? whenOf(reminder.at, allWords.locale) : words.noTime}
                  </span>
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
                      onAccept?.(suggestion);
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

      {notes.length > 0 && (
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
      )}
    </div>
  );
}
