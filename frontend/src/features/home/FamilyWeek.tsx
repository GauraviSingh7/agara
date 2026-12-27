import { useWords } from "../../voice/words";
import { clockOf } from "../../voice/when";
import type { Friend, Reminder } from "./data";

interface Entry {
  kind: "call" | "reminder";
  what: string;
  at: string;
}

const DAYS = 7;

/** Midnight at the start of `date`'s day, on this phone's clock. */
const startOfDay = (date: Date) => new Date(date.getFullYear(), date.getMonth(), date.getDate());

/**
 * The next seven days, like a calendar on the kitchen wall: today first, each person's call and
 * each reminder on its own day. Only what Agara itself knows; the Google calendar is shown apart.
 */
export function FamilyWeek({
  friends,
  reminders,
  now = new Date(),
}: {
  friends: Friend[];
  reminders: Reminder[];
  now?: Date;
}) {
  const words = useWords();
  const home = words.home;
  const first = startOfDay(now);
  const days = Array.from({ length: DAYS }, (_, index) => {
    const day = new Date(first);
    day.setDate(first.getDate() + index);
    return day;
  });
  const entries: Entry[] = [
    ...friends.flatMap((friend) =>
      friend.nextCall ? [{ kind: "call" as const, what: friend.name, at: friend.nextCall }] : [],
    ),
    ...reminders.flatMap((reminder) =>
      reminder.at ? [{ kind: "reminder" as const, what: reminder.title, at: reminder.at }] : [],
    ),
  ].sort((a, b) => a.at.localeCompare(b.at));
  const onDay = (day: Date) =>
    entries.filter((entry) => startOfDay(new Date(entry.at)).getTime() === day.getTime());
  const isQuiet = days.every((day) => onDay(day).length === 0);
  const part = (day: Date, options: Intl.DateTimeFormatOptions) =>
    new Intl.DateTimeFormat(words.locale, options).format(day);

  return (
    <section className="family-week" aria-labelledby="family-week-title">
      <h2 id="family-week-title" className="family-week__title">
        {home.week}
      </h2>
      {isQuiet && <p className="note">{home.quietWeek}</p>}
      <ol className="family-week__days">
        {days.map((day, index) => {
          const name = `${part(day, { weekday: "long" })} ${part(day, { day: "numeric" })} ${part(day, { month: "long" })}`;
          const isToday = index === 0;
          return (
            <li
              key={day.toISOString()}
              className={`day-tile${isToday ? " day-tile--today" : ""}`}
              aria-label={isToday ? `${home.today}, ${name}` : name}
            >
              <p className="day-tile__weekday" aria-hidden="true">
                {isToday ? home.today : part(day, { weekday: "short" })}
              </p>
              <p className="day-tile__date" aria-hidden="true">
                {part(day, { day: "numeric" })}
              </p>
              <ul className="day-tile__entries">
                {onDay(day).map((entry) => (
                  <li key={`${entry.kind}-${entry.what}-${entry.at}`} className={`day-chip day-chip--${entry.kind}`}>
                    <span className="day-chip__what">{entry.what}</span>
                    <span className="day-chip__when">{clockOf(entry.at, words.locale)}</span>
                  </li>
                ))}
              </ul>
            </li>
          );
        })}
      </ol>
    </section>
  );
}
