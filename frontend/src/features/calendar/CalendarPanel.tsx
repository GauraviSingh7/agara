import { useEffect, useState } from "react";
import { Doodle } from "../../ui/Doodle";
import { type CalendarLink, getCalendar, startConnecting } from "./api";
import { useCalendarWords } from "./words";
import "./calendar.css";

type View = "WEEK" | "AGENDA" | "MONTH";
const VIEWS: View[] = ["WEEK", "AGENDA", "MONTH"];

/**
 * Google's own page for a calendar, with its chrome taken away and our colours asked for: the paper
 * behind it, and Tangerine for the events, the warmest colour Google allows for a calendar.
 */
const embedUrl = (email: string, view: View): string => {
  const zone = Intl.DateTimeFormat().resolvedOptions().timeZone;
  const options = new URLSearchParams({
    src: email,
    color: "#F4511E",
    ctz: zone,
    mode: view,
    showTitle: "0",
    showPrint: "0",
    showTabs: "0",
    showCalendars: "0",
    showTz: "0",
    bgcolor: "#fbf5ea",
  });
  return `https://calendar.google.com/calendar/embed?${options}`;
};

/**
 * Your week, from your own Google Calendar, once you have linked it. Until then it says what linking
 * gives you, with the button to do it. Where the server cannot link calendars at all, it says that.
 *
 * It is read again when `planned` changes, which is any text that stands for what is planned now.
 */
export function CalendarPanel(_props: { planned?: string }) {
  const words = useCalendarWords();
  const [link, setLink] = useState<CalendarLink | null>(null);
  const [isBusy, setIsBusy] = useState(false);
  const [hasFailed, setHasFailed] = useState(false);
  const [isUnreachable, setIsUnreachable] = useState(false);
  const [view, setView] = useState<View>("WEEK");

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
      <header className="calendar__head">
        <span className="calendar__badge" aria-hidden="true">
          <Doodle kind="sun" />
        </span>
        <div className="calendar__heading">
          <h2 id="calendar-title" className="title">
            {words.viewTitle}
          </h2>
          {link.is_connected && <p className="note">{words.fromGoogle}</p>}
        </div>
        {link.is_connected && link.email && (
          <div className="calendar__views">
            {VIEWS.map((each) => (
              <button
                key={each}
                type="button"
                className="calendar__view"
                aria-pressed={view === each}
                onClick={() => setView(each)}
              >
                {words.views[each]}
              </button>
            ))}
          </div>
        )}
      </header>
      {link.is_connected && link.email ? (
        <>
          <div className="calendar__paper">
            <iframe
              key={view}
              className="calendar__frame"
              title={words.frameTitles[view]}
              src={embedUrl(link.email, view)}
            />
          </div>
          <div className="calendar__foot">
            <p className="note">{words.signInNote}</p>
            <a
              className="button button--quiet button--inline"
              href="https://calendar.google.com/calendar/r"
              target="_blank"
              rel="noreferrer"
            >
              {words.openGoogle}
            </a>
          </div>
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
