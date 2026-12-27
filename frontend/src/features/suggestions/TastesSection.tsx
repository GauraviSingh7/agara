import { type FormEvent, useEffect, useRef, useState } from "react";
import "./suggestions.css";
import { HttpError } from "../../voice/http";
import { useWords } from "../../voice/words";
import { AreaFields } from "./AreaFields";
import { getTastes, KINDS, NEEDS, saveArea, saveTastes, type Tastes } from "./api";
import { useSuggestionWords } from "./words";

const MOST_FAVOURITES = 2;

/** What you like, for suggesting places. It sits in settings, and shows nothing where the server
 * can't offer it. */
export function TastesSection() {
  const words = useSuggestionWords().tastes;
  const [loaded, setLoaded] = useState<Tastes | null>(null);
  const section = useRef<HTMLElement>(null);

  useEffect(() => {
    getTastes().then(
      ({ set: _set, ...tastes }) => {
        // Anything else means there is no such address yet.
        if (Array.isArray(tastes.favourites)) setLoaded(tastes);
      },
      () => undefined,
    );
  }, []);

  // A card links straight here, and the section only appears once it has loaded.
  useEffect(() => {
    if (loaded && window.location.hash === "#tastes") section.current?.scrollIntoView?.();
  }, [loaded !== null]);

  if (!loaded) return null;
  return (
    <section ref={section} id="tastes" className="setup__group" aria-labelledby="tastes-title">
      <h2 id="tastes-title" className="setup__legend" data-step="06">
        {words.title}
      </h2>
      <p className="note">{words.private}</p>
      <TastesForm initial={loaded} />
    </section>
  );
}

const trimmed = (typed: string | null) => typed?.trim() || null;

function TastesForm({ initial }: { initial: Tastes }) {
  const all = useSuggestionWords();
  const words = all.tastes;
  const failed = useWords().chat.failed;
  const [tastes, setTastes] = useState(initial);
  const [state, setState] = useState<"idle" | "busy" | "saved" | "cleared">("idle");
  const [problem, setProblem] = useState<string | null>(null);
  const change = (changes: Partial<Tastes>) => {
    setState("idle");
    setTastes((before) => ({ ...before, ...changes }));
  };
  const flip = <T,>(list: T[], item: T) =>
    list.includes(item) ? list.filter((other) => other !== item) : [...list, item];

  async function attempt(work: () => Promise<unknown>, done: "saved" | "cleared") {
    setState("busy");
    setProblem(null);
    try {
      await work();
      setState(done);
    } catch (error) {
      setProblem((error instanceof HttpError && error.message) || failed);
      setState("idle");
    }
  }

  const save = (event: FormEvent) => {
    event.preventDefault();
    // Blank is the same as none.
    const typed = { home_area: trimmed(tastes.home_area), city: trimmed(tastes.city) };
    void attempt(() => saveTastes({ ...tastes, ...typed }), "saved");
  };

  // Gone from the server at once, and nothing else on the form is saved with it.
  const clear = () =>
    void attempt(async () => {
      const none = { home_area: null, city: null };
      await saveArea(none);
      setTastes((before) => ({ ...before, ...none }));
    }, "cleared");

  const hasArea = Boolean(tastes.home_area || tastes.city);

  return (
    <form className="setup__tastes" onSubmit={save}>
      <div className="stack">
        <p>{words.pick}</p>
        <ul className="suggestions">
          {KINDS.map((kind) => {
            const isEnjoyed = tastes.favourites.includes(kind);
            const isCrossed = tastes.crossed === kind;
            return (
              <li key={kind} className="taste">
                <span className="taste__name">{all.kinds[kind]}</span>
                <button
                  type="button"
                  className="toggle"
                  aria-pressed={isEnjoyed}
                  aria-label={words.enjoyOf(all.kinds[kind])}
                  disabled={!isEnjoyed && tastes.favourites.length >= MOST_FAVOURITES}
                  onClick={() =>
                    change({
                      favourites: flip(tastes.favourites, kind),
                      crossed: isCrossed ? null : tastes.crossed,
                    })
                  }
                >
                  {words.enjoy}
                </button>
                <button
                  type="button"
                  className="toggle"
                  aria-pressed={isCrossed}
                  aria-label={words.avoidOf(all.kinds[kind])}
                  onClick={() =>
                    change({
                      crossed: isCrossed ? null : kind,
                      favourites: tastes.favourites.filter((other) => other !== kind),
                    })
                  }
                >
                  {words.avoid}
                </button>
              </li>
            );
          })}
        </ul>
      </div>

      <details open={initial.needs.length > 0}>
        <summary className="taste__summary">{words.needsTitle}</summary>
        <div className="stack">
          {NEEDS.map((need) => (
            <label key={need} className="check">
              <input
                type="checkbox"
                checked={tastes.needs.includes(need)}
                onChange={() => change({ needs: flip(tastes.needs, need) })}
              />
              <span>{words.needs[need]}</span>
            </label>
          ))}
        </div>
      </details>

      <label className="field">
        <span className="field__label">{words.price}</span>
        <select
          value={tastes.price_ceiling}
          onChange={(event) =>
            change({ price_ceiling: Number(event.target.value) as Tastes["price_ceiling"] })
          }
        >
          {words.prices.map((price, band) => (
            <option key={price} value={band}>
              {price}
            </option>
          ))}
        </select>
      </label>

      <fieldset className="choices">
        <legend>{all.area.title}</legend>
        <div className="stack">
          {/* One without the other finds nothing, so either both are filled or neither. */}
          <AreaFields value={tastes} isRequired={hasArea} onChange={change} />
          {hasArea && (
            <button
              type="button"
              className="button button--plain"
              disabled={state === "busy"}
              onClick={clear}
            >
              {all.area.clear}
            </button>
          )}
        </div>
      </fieldset>

      {problem && (
        <p className="note note--problem" role="alert">
          {problem}
        </p>
      )}
      <button type="submit" className="button button--quiet" disabled={state === "busy"}>
        {words.save}
      </button>
      {/* Always there, so that it is heard when it fills. */}
      <p className="note" role="status">
        {state === "saved" ? words.saved : state === "cleared" ? all.area.cleared : ""}
      </p>
    </form>
  );
}
