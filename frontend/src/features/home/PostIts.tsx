import type { CSSProperties } from "react";
import { clockOf, dayOf } from "../../voice/when";
import { useWords } from "../../voice/words";
import type { Availability } from "./data";

interface PostItsProps {
  availability: Availability[];
  /** Ask the agent for a call at a time someone is free. */
  onAsk: (person: string, when: string) => void;
}

/** When each person is free, on little notes stuck up to glance at. Tap a time to ask for it. */
export function PostIts({ availability, onAsk }: PostItsProps) {
  const allWords = useWords();
  const words = allWords.home;
  const { locale } = allWords;

  return (
    <section className="postits" aria-labelledby="postits-title">
      <header className="postits__head">
        <h2 id="postits-title" className="title">
          {words.freeTimes}
        </h2>
        <p className="note">{words.freeTimesBody}</p>
      </header>
      {availability.length === 0 ? (
        <p className="note">{words.noFreeTimes}</p>
      ) : (
        <ul className="postits__wall">
          {availability.map((person, index) => (
            <li key={person.id} className="postit" style={{ "--n": index } as CSSProperties}>
              <p className="postit__name">{person.person}</p>
              <ul className="postit__times">
                {person.windows.map((window) => (
                  <li key={window.start}>
                    <button
                      type="button"
                      className="postit__time"
                      onClick={() => onAsk(person.person, `${dayOf(window.start, locale)}, ${clockOf(window.start, locale)}`)}
                    >
                      <span>{dayOf(window.start, locale)}</span>
                      <strong>
                        {clockOf(window.start, locale)} – {clockOf(window.end, locale)}
                      </strong>
                    </button>
                  </li>
                ))}
              </ul>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
