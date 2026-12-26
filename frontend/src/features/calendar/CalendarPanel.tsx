import { useEffect, useState } from "react";
import { type CalendarLink, getCalendar, startConnecting } from "./api";
import { useCalendarWords } from "./words";
import "./calendar.css";

/** Google's own page for a calendar, with the chrome taken away. It shows a week. */
const embedUrl = (email: string): string => {
  const zone = Intl.DateTimeFormat().resolvedOptions().timeZone;
  const options = new URLSearchParams({
    src: email,
    ctz: zone,
    mode: "WEEK",
    showTitle: "0",
    showPrint: "0",
    showTabs: "0",
    showCalendars: "0",
    showTz: "0",
    bgcolor: "#f4eedf",
  });
  return `https://calendar.google.com/calendar/embed?${options}`;
};

/**
 * Your week, from your own Google Calendar, once you have linked it. Until then it says what linking
 * gives you, with the button to do it. Where the server cannot link calendars at all, it says that.
 */
export function CalendarPanel() {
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
      {link.is_connected && link.email ? (
        <>
          <iframe className="calendar__frame" title={words.frameTitle} src={embedUrl(link.email)} />
          <p className="note">{words.signInNote}</p>
        </>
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
