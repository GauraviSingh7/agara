import { request } from "../../voice/http";
import { clockOf, dateOf, weekdayOf, whenOf } from "../../voice/when";
import { useWords, type Words } from "../../voice/words";
import type { Run } from "./AgentCard";
import type { ReminderCard, ReminderLine, Repeats } from "./api";

const finish = (id: string) => request<void>(`/v1/reminders/${id}/done`, { method: "POST" });
const remove = (id: string) => request<void>(`/v1/reminders/${id}`, { method: "DELETE" });

const putBack = (id: string) => request<void>(`/v1/reminders/${id}/back`, { method: "POST" });

interface Doing {
  isBusy: boolean;
  run: Run;
}

/** "Every Sunday at 9:00 am". */
export function repeatsOf(at: string, repeats: Repeats, words: Words): string {
  const { locale, chat } = words;
  const clock = clockOf(at, locale);
  switch (repeats) {
    case "weekly":
      return chat.repeats.weekly(weekdayOf(at, locale), clock);
    case "monthly":
      return chat.repeats.monthly(new Date(at).getDate(), clock);
    case "yearly":
      return chat.repeats.yearly(dateOf(at, locale));
    default:
      return chat.repeats[repeats](clock);
  }
}

/** One reminder: just kept, or due now. */
export function ReminderView({ card, isBusy, run }: Doing & { card: ReminderCard }) {
  const words = useWords();
  const { chat } = words;
  const isOver = card.state === "done" || card.state === "cancelled";
  return (
    <>
      <h2 className="card__title">
        {card.state === "done"
          ? chat.reminderDone
          : card.state === "cancelled"
            ? chat.reminderRemoved
            : card.is_due
              ? chat.reminderDue
              : chat.reminderKept}
      </h2>
      <p>{card.what}</p>
      {card.state === "pending" && !card.is_due && (
        <p className="note">
          {card.at ? whenOf(card.at, words.locale) : card.next_free ? chat.reminderNextFree : chat.reminderNoTime}
        </p>
      )}
      {!isOver && card.at && card.repeats && (
        <p className="note">{repeatsOf(card.at, card.repeats, words)}</p>
      )}
      {!isOver && !card.is_due && card.is_only_once && (
        <p className="note">{chat.reminderOnlyOnce}</p>
      )}
      {!isOver && (
        <button
          type="button"
          // Removing is never the big button: it is easily taken for "OK".
          className={`button ${card.is_due ? "button--main" : "button--plain"}`}
          disabled={isBusy}
          onClick={() => run(() => (card.is_due ? finish : remove)(card.reminder_id))}
        >
          {card.is_due ? chat.markDone : card.repeats ? chat.stopReminder : chat.removeReminder}
        </button>
      )}
      {!isOver && card.is_due && card.repeats && (
        <button
          type="button"
          className="button button--plain"
          disabled={isBusy}
          onClick={() => run(() => remove(card.reminder_id))}
        >
          {chat.stopReminder}
        </button>
      )}
      {card.state === "cancelled" && (
        <button
          type="button"
          className="button button--quiet"
          disabled={isBusy}
          onClick={() => run(() => putBack(card.reminder_id))}
        >
          {chat.putBackReminder}
        </button>
      )}
    </>
  );
}

/** Everything still open. */
export function ReminderList({ list, isBusy, run }: Doing & { list: ReminderLine[] }) {
  const words = useWords();
  if (list.length === 0) return <p>{words.chat.noReminders}</p>;
  return (
    <>
      <h2 className="card__title">{words.chat.yourReminders}</h2>
      <ul className="lines">
        {list.map((one) => (
          <li key={one.reminder_id} className="lines__one">
            <span>
              {one.what}
              {one.at && <span className="note lines__when">{whenOf(one.at, words.locale)}</span>}
              {one.next_free && one.state === "pending" && (
                <span className="note lines__when">{words.chat.reminderNextFree}</span>
              )}
              {one.at && one.repeats && (
                <span className="note lines__when">{repeatsOf(one.at, one.repeats, words)}</span>
              )}
            </span>
            <button
              type="button"
              className="button button--quiet"
              aria-label={words.chat.markDoneOf(one.what)}
              disabled={isBusy}
              onClick={() => run(() => finish(one.reminder_id))}
            >
              {words.chat.markDone}
            </button>
          </li>
        ))}
      </ul>
    </>
  );
}
