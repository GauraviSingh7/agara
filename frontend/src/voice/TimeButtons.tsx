import "./voice.css";
import { useWords } from "./words";
import { clockOf, dayOf } from "./when";

interface TimeButtonsProps {
  options: string[];
  isBusy: boolean;
  /** What the last button says, where it does more than say no. */
  noneLabel?: string;
  /** Called with null when none of the times suit. */
  onAnswer: (start: string | null) => void;
}

/**
 * The times on offer, each a large button: a page of the calendar for the date, the weekday and the
 * clock beside it, and a chevron. One tap is the whole answer. The date is said once, by the calendar page.
 */
export function TimeButtons({ options, isBusy, noneLabel, onAnswer }: TimeButtonsProps) {
  const words = useWords();
  return (
    <div className="stack">
      <div className="time-options">
        {options.map((start) => (
          <button
            key={start}
            type="button"
            className="time-option"
            disabled={isBusy}
            aria-label={`${dayOf(start, words.locale)}, ${clockOf(start, words.locale)}`}
            onClick={() => onAnswer(start)}
          >
            <DateLeaf start={start} locale={words.locale} />
            <span className="time-option__when">
              <span className="time-option__day">{weekdayOf(start, words.locale)}</span>
              <strong className="time-option__clock">{clockOf(start, words.locale)}</strong>
            </span>
            <span className="time-option__go" aria-hidden="true">
              ›
            </span>
          </button>
        ))}
      </div>
      <button
        type="button"
        className="button button--quiet"
        disabled={isBusy}
        onClick={() => onAnswer(null)}
      >
        {noneLabel ?? words.times.none}
      </button>
    </div>
  );
}

const weekdayOf = (start: string, locale: string) =>
  new Intl.DateTimeFormat(locale, { weekday: "long" }).format(new Date(start));

/** A small page of a calendar for the day, so that a time is seen at once as a date. */
function DateLeaf({ start, locale }: { start: string; locale: string }) {
  const date = new Date(start);
  const part = (options: Intl.DateTimeFormatOptions) => new Intl.DateTimeFormat(locale, options).format(date);
  return (
    <span className="date-leaf" aria-hidden="true">
      <span className="date-leaf__month">{part({ month: "short" })}</span>
      <span className="date-leaf__day">{part({ day: "numeric" })}</span>
    </span>
  );
}
