import { useEffect, useState } from "react";
import { type CalendarLink, getCalendar, startConnecting } from "./api";
import { Week } from "./Week";
import { useCalendarWords } from "./words";
import "./calendar.css";

/**
 * Your week, from your own Google Calendar, once you have linked it. Until then it says what linking
 * gives you, with the button to do it. Where the server cannot link calendars at all, it says that.
 *
 * It is read again when `planned` changes, which is any text that stands for what is planned now.
 */
export function CalendarPanel({ planned }: { planned?: string }) {
  const words = useCalendarWords();
  const [link, setLink] = useState<CalendarLink | null>(null);
  const [isBusy, setIsBusy] = useState(false);
  const [hasFailed, setHasFailed] = useState(false);
  const [isUnreachable, setIsUnreachable] = useState(false);

  const load = () => {
    setIsUnreachable(false);
    void getCalendar().then(setLink, () => setIsUnreachable(true));
  };
  useEffect(load, []);

  const connect = async () => {
    setIsBusy(true);
    setHasFailed(false);
    try {
      const { url } = await startConnecting();
      window.location.assign(url);
    } catch {
      setHasFailed(true);
      setIsBusy(false);
    }
  };

  if (isUnreachable) {
    return (
      <section className="calendar" aria-labelledby="calendar-title">
        <h2 id="calendar-title" className="title">
          {words.viewTitle}
        </h2>
        <div className="calendar__link" role="alert">
          <p className="lede">{words.unreachable}</p>
          <button type="button" className="button button--quiet button--inline" onClick={load}>
            {words.tryAgain}
          </button>
        </div>
      </section>
    );
  }
  if (!link) return null;
  return (
    <section className="calendar" aria-labelledby="calendar-title">
      <h2 id="calendar-title" className="title">
        {words.viewTitle}
      </h2>
      {link.is_connected ? (
        <Week planned={planned} email={link.email} />
      ) : (
        <div className="calendar__link">
          <p className="lede">{link.is_available ? words.linkToSee : words.notSetUp}</p>
          {hasFailed && (
            <p className="note note--problem" role="alert">
              {words.failed}
            </p>
          )}
          {link.is_available && (
            <button
              type="button"
              className="button button--main button--inline"
              disabled={isBusy}
              onClick={() => void connect()}
            >
              {words.connect}
            </button>
          )}
        </div>
      )}
    </section>
  );
}
