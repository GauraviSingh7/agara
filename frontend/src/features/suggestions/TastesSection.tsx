import { useEffect, useRef, useState } from "react";
import "./suggestions.css";
import { HttpError } from "../../voice/http";
import { useWords } from "../../voice/words";
import { type Area, getTastes, KINDS, listAreas, NEEDS, saveTastes, type Tastes } from "./api";
import { useSuggestionWords } from "./words";

const MOST_FAVOURITES = 2;

/** What you like, for suggesting places. It sits in settings, and shows nothing where the server
 * can't offer it. */
export function TastesSection() {
  const words = useSuggestionWords().tastes;
  const [loaded, setLoaded] = useState<{ tastes: Tastes; areas: Area[] } | null>(null);
  const section = useRef<HTMLElement>(null);

  useEffect(() => {
    void Promise.all([getTastes(), listAreas().catch(() => [])]).then(
      ([{ set: _set, ...tastes }, areas]) => {
        // Anything else means there is no such address yet.
        if (Array.isArray(tastes.favourites)) setLoaded({ tastes, areas });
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
      <TastesForm initial={loaded.tastes} areas={loaded.areas} />
    </section>
  );
}

function TastesForm({ initial, areas }: { initial: Tastes; areas: Area[] }) {
  const all = useSuggestionWords();
  const words = all.tastes;
  const failed = useWords().chat.failed;
  const [tastes, setTastes] = useState(initial);
  const [state, setState] = useState<"idle" | "busy" | "saved">("idle");
  const [problem, setProblem] = useState<string | null>(null);
  const change = (changes: Partial<Tastes>) => {
    setState("idle");
    setTastes((before) => ({ ...before, ...changes }));
  };
  const flip = <T,>(list: T[], item: T) =>
    list.includes(item) ? list.filter((other) => other !== item) : [...list, item];

  async function save() {
    setState("busy");
    setProblem(null);
    try {
      await saveTastes(tastes);
      setState("saved");
    } catch (error) {
      setProblem((error instanceof HttpError && error.message) || failed);
      setState("idle");
    }
  }

  return (
    <>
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

      {areas.length > 0 && (
        <fieldset className="choices">
          <legend>{words.areas}</legend>
          <p className="note">{words.anyArea}</p>
          {areas.map((area) => (
            <label key={area.id} className="check">
              <input
                type="checkbox"
                checked={tastes.areas.includes(area.id)}
                onChange={() => change({ areas: flip(tastes.areas, area.id) })}
              />
              <span>{area.name}</span>
            </label>
          ))}
        </fieldset>
      )}

      {problem && (
        <p className="note note--problem" role="alert">
          {problem}
        </p>
      )}
      <button
        type="button"
        className="button button--quiet"
        disabled={state === "busy"}
        onClick={() => void save()}
      >
        {words.save}
      </button>
      {/* Always there, so that it is heard when it fills. */}
      <p className="note" role="status">
        {state === "saved" ? words.saved : ""}
      </p>
    </>
  );
}
