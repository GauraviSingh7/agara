import { useRef, useState, type KeyboardEvent } from "react";
import { useWords } from "../../voice/words";
import { dayOf } from "../../voice/when";
import type { Friend } from "./data";

const TONES = ["rust", "blue", "ink"] as const;

interface PeopleWheelProps {
  name: string;
  friends: Friend[];
  onSchedule: (friend: Friend) => void;
  onRemind: (friend: Friend) => void;
}

const partOfDay = (hour: number) => (hour < 12 ? "morning" : hour < 17 ? "afternoon" : "evening");

/** Who would you like to talk to: one person in focus, the rest on a wheel beside them. */
export function PeopleWheel({ name, friends, onSchedule, onRemind }: PeopleWheelProps) {
  const words = useWords();
  const [selected, setSelected] = useState(Math.max(0, Math.min(2, friends.length - 1)));
  const group = useRef<HTMLDivElement>(null);
  // The list can get shorter while it is open.
  const place = Math.min(selected, friends.length - 1);
  const friend = friends[place];

  const move = (to: number) => {
    const next = (to + friends.length) % friends.length;
    setSelected(next);
    group.current?.querySelectorAll<HTMLElement>("[role=radio]")[next]?.focus();
  };

  const onKeyDown = (event: KeyboardEvent) => {
    if (event.key === "ArrowDown" || event.key === "ArrowRight") move(place + 1);
    else if (event.key === "ArrowUp" || event.key === "ArrowLeft") move(place - 1);
    else return;
    event.preventDefault();
  };

  return (
    <section className="wheel" aria-labelledby="wheel-title">
      <div className="wheel__heading settle">
        <p className="eyebrow">{words.home.greeting(partOfDay(new Date().getHours()), name)}</p>
        <h1 id="wheel-title" className="display">
          {words.chat.hello}
        </h1>
      </div>

      {friend ? (
        <>
          <div className="wheel__focus" aria-live="polite">
            <div className={`avatar avatar--${TONES[place % TONES.length]}`} aria-hidden="true">
              <span>{friend.name.slice(0, 1)}</span>
            </div>
            <p className="wheel__name">{friend.name}</p>
            <p className="note">
              {friend.nextCall
                ? words.home.callOn(dayOf(friend.nextCall, words.locale))
                : words.home.noCall}
            </p>
            <div className="wheel__actions">
              <button
                type="button"
                className="button button--main button--inline"
                onClick={() => onSchedule(friend)}
              >
                {words.home.scheduleCall}
              </button>
              <button
                type="button"
                className="button button--quiet button--inline"
                onClick={() => onRemind(friend)}
              >
                {words.home.addReminder}
              </button>
            </div>
          </div>

          <div
            ref={group}
            className="wheel__tags"
            role="radiogroup"
            aria-label={words.home.people}
            onKeyDown={onKeyDown}
          >
            {friends.map((other, index) => {
              const offset = index - place;
              return (
                <button
                  key={other.id}
                  type="button"
                  role="radio"
                  aria-checked={index === place}
                  tabIndex={index === place ? 0 : -1}
                  className="tag"
                  data-hidden={Math.abs(offset) > 3 || undefined}
                  style={{ "--offset": offset } as React.CSSProperties}
                  onClick={() => setSelected(index)}
                >
                  {other.name}
                </button>
              );
            })}
          </div>
        </>
      ) : (
        <p className="lede">{words.home.nobodyYet}</p>
      )}
    </section>
  );
}
