import { useCallback, useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { useWords } from "../../voice/words";
import { openInChat } from "../chat/opened";
import { type Alert, type Alerts, getAlerts, NO_ALERTS, readAlerts } from "./api";
import { useAlertWords } from "./words";
import "./bell.css";

// How often the bell looks again while the page is open.
const EVERY_MS = 30_000;

/**
 * The bell in the bar: who linked with you, and what the people you are linked with put on their
 * board. Opening it reads them all, though each keeps its dot until the bell is closed.
 */
export function Bell() {
  const words = useAlertWords();
  const { locale } = useWords();
  const [found, setFound] = useState<Alerts>(NO_ALERTS);
  const [isOpen, setIsOpen] = useState(false);
  const box = useRef<HTMLDivElement>(null);
  // Opening the bell reads it. A look that began before then would bring back the old count.
  const opened = useRef(0);
  const reading = useRef<Promise<unknown>>(Promise.resolve());

  const load = useCallback(async () => {
    const since = opened.current;
    try {
      await reading.current;
      const fresh = await getAlerts();
      if (since === opened.current) setFound(fresh);
    } catch {
      // Offline, or signed out: the bell stays as it was.
    }
  }, []);

  useEffect(() => {
    void load();
    const timer = setInterval(() => void load(), EVERY_MS);
    const again = () => void load();
    window.addEventListener("focus", again);
    return () => {
      clearInterval(timer);
      window.removeEventListener("focus", again);
    };
  }, [load]);

  useEffect(() => {
    if (!isOpen) return;
    const outside = (event: MouseEvent) => {
      if (!box.current?.contains(event.target as Node)) setIsOpen(false);
    };
    const escape = (event: KeyboardEvent) => event.key === "Escape" && setIsOpen(false);
    document.addEventListener("mousedown", outside);
    document.addEventListener("keydown", escape);
    return () => {
      document.removeEventListener("mousedown", outside);
      document.removeEventListener("keydown", escape);
    };
  }, [isOpen]);

  const toggle = () => {
    if (isOpen) {
      setIsOpen(false);
      // Read now, so the dots go too.
      setFound((before) => ({ ...before, items: before.items.map((item) => ({ ...item, is_read: true })) }));
      return;
    }
    setIsOpen(true);
    if (found.unread > 0) {
      opened.current += 1;
      setFound((before) => ({ ...before, unread: 0 }));
      reading.current = readAlerts().catch(() => undefined);
    }
  };

  const line = (alert: Alert) =>
    alert.kind === "board" ? words.board(alert.nickname, alert.title ?? "") : words[alert.kind](alert.nickname);
  const to = (alert: Alert) => {
    if (alert.message_id) return `/?message=${alert.message_id}`;
    if (alert.kind === "linked") return `/people/${alert.person_id}`;
    return alert.kind === "board" ? "/board" : "/";
  };

  return (
    <div className="bell" ref={box}>
      <button
        type="button"
        className="bell__button"
        aria-label={found.unread > 0 ? words.bellNew(found.unread) : words.bell}
        aria-expanded={isOpen}
        onClick={toggle}
      >
        <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true">
          <path
            d="M12 3a6 6 0 0 0-6 6v3.6L4.4 15.4A1 1 0 0 0 5.3 17h13.4a1 1 0 0 0 .9-1.6L18 12.6V9a6 6 0 0 0-6-6Zm-2.5 15.5a2.5 2.5 0 0 0 5 0"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.7"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
        {found.unread > 0 && (
          <span className="bell__count" aria-hidden="true">
            {found.unread > 9 ? "9+" : found.unread}
          </span>
        )}
      </button>
      {isOpen && (
        <div className="bell__panel" role="region" aria-label={words.bell}>
          <p className="bell__title">{words.bell}</p>
          {found.items.length === 0 ? (
            <p className="bell__empty">{words.empty}</p>
          ) : (
            <ul className="bell__list">
              {found.items.map((alert) => (
                <li key={alert.id}>
                  <Link
                    to={to(alert)}
                    className={`bell__item${alert.is_read ? "" : " bell__item--new"}`}
                    onClick={() => {
                      setIsOpen(false);
                      // The chat may be open already, on the home page, and then it hears of it here.
                      if (alert.message_id) openInChat(alert.message_id);
                    }}
                  >
                    <span className="bell__avatar" aria-hidden="true">
                      {Array.from(alert.nickname)[0]?.toUpperCase()}
                    </span>
                    <span className="bell__text">
                      <span className="bell__line">{line(alert)}</span>
                      <span className="bell__when">{ago(alert.created_at, locale, words.justNow)}</span>
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}

/** "2 min ago", "yesterday", in the reader's language. */
function ago(at: string, locale: string, justNow: string): string {
  const seconds = (new Date(at).getTime() - Date.now()) / 1000;
  const say = new Intl.RelativeTimeFormat(locale, { numeric: "auto", style: "short" });
  const steps: [Intl.RelativeTimeFormatUnit, number][] = [
    ["minute", 60],
    ["hour", 3600],
    ["day", 86400],
    ["week", 604800],
  ];
  if (Math.abs(seconds) < 60) return justNow;
  let shown: [Intl.RelativeTimeFormatUnit, number] = steps[0]!;
  for (const step of steps) if (Math.abs(seconds) >= step[1]) shown = step;
  return say.format(Math.round(seconds / shown[1]), shown[0]);
}
