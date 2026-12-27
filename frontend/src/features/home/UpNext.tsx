import { useState } from "react";
import { useWords } from "../../voice/words";
import { clockOf } from "../../voice/when";
import { stopWeekly } from "../chat/api";
import { Place } from "../chat/Place";
import type { UpcomingCall } from "./data";

/** The next call or meeting, set like a page torn from a calendar. */
export function UpNext({
  call,
  onChanged,
}: {
  call: UpcomingCall | null;
  /** Something changed on the server, so what is shown should be asked for again. */
  onChanged: () => Promise<void>;
}) {
  const words = useWords();
  const [isStopping, setIsStopping] = useState(false);
  const [hasFailed, setHasFailed] = useState(false);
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
          {call.way === "in_person"
            ? words.home.meet.with(call.person, clockOf(call.start, words.locale))
            : words.home.callWith(call.person, clockOf(call.start, words.locale))}
        </p>
        {call.way === "in_person" ? (
          // Nothing to join and nobody to ring, so only where to go.
          <Place place={call.place} nickname={call.person} />
        ) : (
          <p className="note">{words.home.minutesOn(call.minutes, call.way)}</p>
        )}
        {call.way === "in_person" ? null : call.joinUrl ? (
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
        {call.isWeekly && (
          <div className="stack">
            <p className="note">
              {call.isMine ? words.chat.weekly.mine(call.person) : words.chat.weekly.theirs(call.person)}
            </p>
            {hasFailed && (
              <p className="note note--problem" role="alert">
                {words.chat.failed}
              </p>
            )}
            <button
              type="button"
              className="button button--plain button--inline"
              disabled={isStopping}
              onClick={async () => {
                setIsStopping(true);
                setHasFailed(false);
                try {
                  await stopWeekly(call.momentId);
                  await onChanged();
                } catch {
                  setHasFailed(true);
                } finally {
                  setIsStopping(false);
                }
              }}
            >
              {words.chat.weekly.stop}
            </button>
          </div>
        )}
      </div>
    </section>
  );
}
