import { useMemo, useState, type CSSProperties, type KeyboardEvent } from "react";
import { useWords } from "../../voice/words";
import type { Recommendation } from "./data";

type Filter = "all" | "book" | "film";
const FILTERS: Filter[] = ["all", "book", "film"];
/** Open on the third, so there are covers on both sides of the one in front. */
const FIRST = 2;

interface CoverflowProps {
  items: Recommendation[];
  onSchedule: (name: string) => void;
}

/** Books and films people have suggested, as a row of covers with one in front. */
export function Coverflow({ items, onSchedule }: CoverflowProps) {
  const words = useWords().home;
  const [filter, setFilter] = useState<Filter>("all");
  const [index, setIndex] = useState(FIRST);
  const shown = useMemo(
    () => items.filter((item) => filter === "all" || item.kind === filter),
    [items, filter],
  );
  const current = shown[Math.min(index, shown.length - 1)];
  if (!current) return null;
  const place = shown.indexOf(current);

  const go = (to: number) => setIndex(Math.max(0, Math.min(shown.length - 1, to)));
  const onKeyDown = (event: KeyboardEvent) => {
    if (event.key === "ArrowRight") go(place + 1);
    else if (event.key === "ArrowLeft") go(place - 1);
    else return;
    event.preventDefault();
  };
  const label = (value: Filter) =>
    value === "all" ? words.all : value === "book" ? words.books : words.films;

  return (
    <section className="flow haze haze--night" aria-labelledby="flow-title">
      <header className="flow__head">
        <h1 id="flow-title" className="title">
          {words.talkAbout}
        </h1>
        <div className="flow__filters" role="tablist">
          {FILTERS.map((value) => (
            <button
              key={value}
              type="button"
              role="tab"
              aria-selected={filter === value}
              className="flow__filter"
              onClick={() => {
                setFilter(value);
                setIndex(FIRST);
              }}
            >
              {label(value)}
            </button>
          ))}
        </div>
      </header>

      <div
        className="flow__stage"
        role="group"
        aria-roledescription="carousel"
        aria-label={words.talkAbout}
        tabIndex={0}
        onKeyDown={onKeyDown}
      >
        {shown.map((item, at) => {
          const offset = at - place;
          return (
            <button
              key={item.id}
              type="button"
              className={`cover cover--${item.tone}`}
              data-hidden={Math.abs(offset) > 3 || undefined}
              style={{ "--offset": offset, "--distance": Math.abs(offset) } as CSSProperties}
              tabIndex={offset === 0 ? 0 : -1}
              aria-current={offset === 0 || undefined}
              aria-label={`${item.title}, ${item.byline}`}
              onClick={() => go(at)}
            >
              <span className="cover__kind">{words.kinds[item.kind]}</span>
              <span className="cover__title">{item.title}</span>
              <span className="cover__byline">{item.byline}</span>
            </button>
          );
        })}
      </div>

      <div className="flow__caption">
        <button
          type="button"
          className="flow__step"
          aria-label={words.previous}
          disabled={place === 0}
          onClick={() => go(place - 1)}
        >
          ←
        </button>
        <div className="flow__text" aria-live="polite">
          <p className="flow__name">{current.title}</p>
          <p className="flow__meta">
            {words.kinds[current.kind]}, {current.year}
          </p>
          <p className="flow__line">{current.line}</p>
          <button
            type="button"
            className="button button--light button--inline flow__cta"
            onClick={() => onSchedule(current.from)}
          >
            {words.scheduleWith(current.from)}
          </button>
        </div>
        <button
          type="button"
          className="flow__step"
          aria-label={words.next}
          disabled={place === shown.length - 1}
          onClick={() => go(place + 1)}
        >
          →
        </button>
      </div>
    </section>
  );
}
