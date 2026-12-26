import { useWords } from "../../voice/words";
import { clockOf } from "../../voice/when";
import type { UpcomingCall } from "./data";

/** The next call, set like a page torn from a calendar. */
export function UpNext({ call }: { call: UpcomingCall | null }) {
  const words = useWords();
  if (!call) {
    return (
      <section className="up-next" aria-labelledby="up-next-title">
        <h2 id="up-next-title" className="eyebrow">
          {words.home.upNext}
        </h2>
        <p className="note">{words.home.nothingNext}</p>
      </section>
    );
  }
  const start = new Date(call.start);
  const part = (options: Intl.DateTimeFormatOptions) =>
    new Intl.DateTimeFormat(words.locale, options).format(start);
  return (
    <section className="up-next" aria-labelledby="up-next-title">
      <h2 id="up-next-title" className="eyebrow">
        {words.home.upNext}
      </h2>
      <time className="leaf" dateTime={call.start}>
        <span className="leaf__weekday">{part({ weekday: "long" })}</span>
        <span className="leaf__day">{part({ day: "numeric" })}</span>
        <span className="leaf__month">{part({ month: "long" })}</span>
      </time>
      <div className="stack">
        <p className="up-next__what">
          {words.home.callWith(call.person, clockOf(call.start, words.locale))}
        </p>
        <p className="note">{words.home.minutesOn(call.minutes, call.way)}</p>
        {call.joinUrl ? (
          <a className="button button--main" href={call.joinUrl} target="_blank" rel="noreferrer">
            {words.times.join}
          </a>
        ) : (
          <p className="note">
            {call.way === "meet"
              ? words.home.noLink
              : call.isMine
                ? words.chat.callThen(call.person)
                : words.chat.waitForCall(call.person)}
          </p>
        )}
      </div>
    </section>
  );
}
