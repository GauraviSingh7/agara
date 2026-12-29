import { useState } from "react";
import { whenOf } from "../../voice/when";
import { useWords } from "../../voice/words";
import { repeatsOf } from "../chat/ReminderViews";
import { AnsweredRows, answeredInvites } from "../linking/LinkAnswers";
import { useLinks } from "../linking/useLinks";
import { finishReminder, type Reminder, type Update } from "./data";

interface UpdatesProps {
  updates: Update[];
  reminders: Reminder[];
  /** Ask the agent to set up a call with someone, from an update that suggests one. */
  onCall: (person: string) => void;
  /** Something was changed on the server, so what is shown should be asked for again. */
  onChanged: () => Promise<void>;
}

/** What has come in from other people, and what you have asked to be reminded of. */
export function Updates({ updates, reminders, onCall, onChanged }: UpdatesProps) {
  const allWords = useWords();
  const words = allWords.home;
  // Ticked off here, and still on its way to the server.
  const [done, setDone] = useState<ReadonlySet<string>>(new Set());
  const [hasFailed, setHasFailed] = useState(false);
  const [dismissed, setDismissed] = useState<ReadonlySet<string>>(new Set());

  const answered = answeredInvites(useLinks().links);
  const shown = updates.filter((update) => !dismissed.has(update.id));
  const total = shown.length + answered.length;
  const waiting = reminders.filter((reminder) => !done.has(reminder.id));
  const flip = (set: ReadonlySet<string>, id: string) => {
    const next = new Set(set);
    if (!next.delete(id)) next.add(id);
    return next;
  };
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
  const when = (start: string | null) => (start ? whenOf(start, allWords.locale) : "");

  const line = (update: Update): string => {
    // The lines that would otherwise speak of a call, or of talking.
    const said = update.isMeeting ? words.meet : words;
    switch (update.kind) {
      case "nudge":
        return update.reason;
      case "request":
        return update.isMeeting
          ? words.meet.updateRequest(update.person)
          : words.updateRequest(update.person, update.minutes);
      case "thought":
        return words.updateThought[update.what](update.person);
      case "moved":
        return said.updateMoved(update.person, when(update.start));
      case "cancelled":
        return said.updateCancelled(update.person, when(update.start));
      case "dropped":
        return said.updateDropped(update.person, when(update.start));
      case "talked":
        return said.updateTalked(update.person);
      case "weekly":
        return words.updateWeekly(update.person);
    }
  };

  return (
    <div className="updates">
      <section aria-labelledby="updates-title">
        <h2 id="updates-title" className="eyebrow">
          {words.updates}
          {total > 0 && <span className="updates__count">{total}</span>}
        </h2>
        {total === 0 && <p className="note">{words.noUpdates}</p>}
        <ul className="rows">
          <AnsweredRows answered={answered} />
          {shown.map((update) => (
            <li key={update.id} className="row row--split">
              <span>
                <span className="row__title">{line(update)}</span>
                {update.kind === "nudge" && <span className="note">{update.person}</span>}
              </span>
              <span className="row__actions">
                {update.kind === "nudge" && (
                  <button
                    type="button"
                    className="icon-button"
                    aria-label={words.accept}
                    onClick={() => {
                      onCall(update.person);
                      setDismissed((before) => flip(before, update.id));
                    }}
                  >
                    +
                  </button>
                )}
                <button
                  type="button"
                  className="icon-button"
                  aria-label={words.dismiss}
                  onClick={() => setDismissed((before) => flip(before, update.id))}
                >
                  ×
                </button>
              </span>
            </li>
          ))}
        </ul>
      </section>

      <section aria-labelledby="reminders-title">
        <h2 id="reminders-title" className="eyebrow">
          {words.reminders}
        </h2>
        <p className="updates__summary" role="status">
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
                    {reminder.at && reminder.repeats
                      ? repeatsOf(reminder.at, reminder.repeats, allWords)
                      : reminder.at
                        ? when(reminder.at)
                        : reminder.nextFree
                          ? allWords.chat.reminderNextFree
                          : words.noTime}
                  </span>
                </span>
                <span className="sr-only">{words.markDone(reminder.title)}</span>
              </label>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
