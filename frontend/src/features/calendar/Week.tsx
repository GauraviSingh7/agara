import { useEffect, useState } from "react";
import { clockOf } from "../../voice/when";
import { useWords } from "../../voice/words";
import { type CalendarEvent, listEvents } from "./api";
import { useCalendarWords } from "./words";

const DAYS = [0, 1, 2, 3, 4, 5, 6];

/** Midnight here, so many days from today. */
const dayFrom = (days: number): Date => {
  const now = new Date();
  return new Date(now.getFullYear(), now.getMonth(), now.getDate() + days);
};

/** Is some of it on this day? A whole day is asked about at noon, which no clock change moves. */
const isOn = (event: CalendarEvent, day: Date, next: Date): boolean => {
  const [start, end] = [new Date(event.start), new Date(event.end)];
  if (event.all_day) {
    const noon = new Date(day.getFullYear(), day.getMonth(), day.getDate(), 12);
    return start <= noon && noon < end;
  }
  return start < next && (end > day || start >= day);
};

/**
 * Seven days from today, with what is in each. The server reads them from the calendar that is
 * connected, so it does not matter which Google account this browser is signed in to.
 */
export function Week({ planned, email }: { planned?: string; email: string | null }) {
  const words = useCalendarWords();
  const { locale } = useWords();
  const [week, setWeek] = useState(0);
  // Which week these belong to, so that one week's events never show under another's days.
  const [shown, setShown] = useState<{ week: number; events: CalendarEvent[] } | null>(null);
  const [hasFailed, setHasFailed] = useState(false);
  const [tries, setTries] = useState(0);

  useEffect(() => {
    let isOld = false;
    listEvents(dayFrom(week * 7), dayFrom(week * 7 + 7)).then(
      (events) => {
        if (isOld) return;
        setShown({ week, events });
        setHasFailed(false);
      },
      () => {
        if (!isOld) setHasFailed(true);
      },
    );
    return () => {
      isOld = true;
    };
  }, [week, planned, tries]);

  // They may have changed something in Google meanwhile.
  useEffect(() => {
    const look = () => {
      if (!document.hidden) setTries((before) => before + 1);
    };
    document.addEventListener("visibilitychange", look);
    return () => document.removeEventListener("visibilitychange", look);
  }, []);

  const events = shown?.week === week ? shown.events : null;
  const part = (date: Date, options: Intl.DateTimeFormatOptions) =>
    new Intl.DateTimeFormat(locale, options).format(date);
  const google = `https://calendar.google.com/calendar/${email ? `?authuser=${encodeURIComponent(email)}` : ""}`;

  return (
    <>
      <div className="calendar__bar">
        <button
          type="button"
          className="button button--quiet button--inline"
          disabled={week === 0}
          onClick={() => setWeek(0)}
        >
          {words.today}
        </button>
        <button
          type="button"
          className="button button--quiet button--inline"
          aria-label={words.before}
          onClick={() => setWeek(week - 1)}
        >
          ‹
        </button>
        <button
          type="button"
          className="button button--quiet button--inline"
          aria-label={words.after}
          onClick={() => setWeek(week + 1)}
        >
          ›
        </button>
        <a className="calendar__open" href={google} target="_blank" rel="noreferrer">
          {words.open}
        </a>
      </div>
      {hasFailed && (
        <div role="alert" className="calendar__bar">
          <p className="note note--problem">{words.unreachable}</p>
          <button
            type="button"
            className="button button--quiet button--inline"
            onClick={() => setTries(tries + 1)}
          >
            {words.tryAgain}
          </button>
        </div>
      )}
      {!events && !hasFailed && (
        <p className="note" role="status">
          {words.loading}
        </p>
      )}
      <ol className="calendar__week">
        {DAYS.map((place) => {
          const [day, next] = [dayFrom(week * 7 + place), dayFrom(week * 7 + place + 1)];
          const isToday = week === 0 && place === 0;
          const here = events?.filter((event) => isOn(event, day, next));
          return (
            <li key={place} className="calendar__day" aria-current={isToday ? "date" : undefined}>
              <h3 className="calendar__date">
                <span>{part(day, { weekday: "short" })}</span>
                <strong>{part(day, { day: "numeric" })}</strong>
                <span>{part(day, { month: "short" })}</span>
              </h3>
              {here?.length === 0 && <p className="note">{words.nothing}</p>}
              {here && here.length > 0 && (
                <ul className="calendar__events">
                  {here.map((event) => (
                    <li key={`${event.start} ${event.title}`} className="calendar__event">
                      <span className="calendar__time">
                        {event.all_day || (new Date(event.start) <= day && new Date(event.end) >= next)
                          ? words.allDay
                          : `${clockOf(event.start, locale)} – ${clockOf(event.end, locale)}`}
                      </span>
                      <span>{event.title || words.unnamed}</span>
                    </li>
                  ))}
                </ul>
              )}
            </li>
          );
        })}
      </ol>
    </>
  );
}
