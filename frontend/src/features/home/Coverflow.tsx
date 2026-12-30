import { useMemo, useState, type CSSProperties, type KeyboardEvent, type ReactNode } from "react";
import { useWords } from "../../voice/words";
import type { Recommendation } from "./data";
import { Picture } from "./Picture";

type Filter = "all" | Recommendation["kind"];
const FILTERS: Filter[] = ["all", "book", "film", "music", "outing"];
/** Open on the third, so there are covers on both sides of the one in front. */
const FIRST = 2;

interface CoverflowProps {
  items: Recommendation[];
  /** What to do about the one in front. */
  action: (item: Recommendation) => ReactNode;
}

/** Books, films, music and outings from your people, as a row of covers with one in front. */
export function Coverflow({ items, action }: CoverflowProps) {
  const words = useWords().home;
  const [filter, setFilter] = useState<Filter>("all");
  const [index, setIndex] = useState(FIRST);
  const shown = useMemo(
    () => items.filter((item) => filter === "all" || item.kind === filter),
    [items, filter],
  );
  // None, when there is nothing under the filter that was chosen. Nothing at all shows nothing at all.
  const current = shown[Math.min(index, shown.length - 1)];
  if (items.length === 0) return null;
  const place = current ? shown.indexOf(current) : 0;
  // Every kind is always offered, so that it is plain what can be put up, even when nothing has been.
  const filters = FILTERS;

  const go = (to: number) => setIndex(Math.max(0, Math.min(shown.length - 1, to)));
  const onKeyDown = (event: KeyboardEvent) => {
    if (event.key === "ArrowRight") go(place + 1);
    else if (event.key === "ArrowLeft") go(place - 1);
    else return;
    event.preventDefault();
  };
  const label = (value: Filter) =>
    ({ all: words.all, book: words.books, film: words.films, music: words.music, outing: words.outings })[value];

  return (
    <section className="flow" aria-labelledby="flow-title">
      <header className="flow__head">
        <h1 id="flow-title" className="title">
          {words.talkAbout}
        </h1>
        <div className="flow__filters" role="tablist">
          {filters.map((value) => (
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

      {!current ? (
        <p className="note flow__none" role="status">
          {words.flowNone(label(filter))}
        </p>
      ) : (
        <>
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
                  aria-label={[item.title, item.byline].filter(Boolean).join(", ")}
                  onClick={() => go(at)}
                >
                  <span className="cover__kind">{words.kinds[item.kind]}</span>
                  <span className="cover__title">{item.title}</span>
                  <span className="cover__byline">{item.byline}</span>
                  {item.picture && <Picture key={item.picture} className="cover__picture" src={item.picture} />}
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
                {[words.kinds[current.kind], current.year].filter(Boolean).join(", ")}
              </p>
              <p className="flow__line">{current.line}</p>
              {action(current)}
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
        </>
      )}
    </section>
  );
}
