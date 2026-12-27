import { useEffect, useRef, useState } from "react";
import { type Area, listAreas } from "../suggestions/api";
import { clockOf } from "../../voice/when";
import { useWords } from "../../voice/words";
import { press, type PressPlace } from "./api";
import type { Act } from "./Nearby";
import { roughCell } from "./position";
import { useNearbyWords } from "./words";

// The server allows no longer than this for a position.
const BUTTON_LASTS_MS = 2 * 60 * 60 * 1000;

interface PressProps {
  personId: string;
  name: string;
  isBusy: boolean;
  act: Act;
  onAnswer: (matched: boolean) => void;
}

/** The two ways to say you are up for a plan: a named area, or the phone's rough position. */
export function Press({ personId, name, isBusy, act, onAnswer }: PressProps) {
  const words = useNearbyWords();
  const { locale } = useWords();
  const [areas, setAreas] = useState<Area[]>([]);
  const [area, setArea] = useState("");
  const [hours] = useState(() => hoursLeftToday(new Date()));
  // About three hours from now, or as late as today goes.
  const [until, setUntil] = useState(() => hours[Math.min(2, hours.length - 1)]!);
  const [position, setPosition] = useState<"idle" | "finding" | "failed">("idle");
  const select = useRef<HTMLSelectElement>(null);

  useEffect(() => {
    listAreas().then(
      (found) => setAreas(Array.isArray(found) ? found : []),
      () => undefined,
    );
  }, []);

  const say = (place: PressPlace, end: string) =>
    act(async () => onAnswer((await press(personId, place, end)).matched));

  async function sayFromPosition() {
    setPosition("finding");
    let cell: string;
    try {
      cell = await roughCell();
    } catch {
      // Refused, no signal, or the download failed. The area way still works.
      setPosition("failed");
      select.current?.focus();
      return;
    }
    setPosition("idle");
    await say({ cell }, new Date(Date.now() + BUTTON_LASTS_MS).toISOString());
  }

  return (
    <>
      <p className="note">{words.limits(name)}</p>
      <form
        className="stack"
        onSubmit={(event) => {
          event.preventDefault();
          void say({ area }, until);
        }}
      >
        <h3 className="eyebrow">{words.chooseArea}</h3>
        <label className="field">
          <span className="field__label">{words.area}</span>
          <select ref={select} required value={area} onChange={(event) => setArea(event.target.value)}>
            <option value="">{words.pickArea}</option>
            {areas.map((one) => (
              <option key={one.id} value={one.id}>
                {one.name}
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          <span className="field__label">{words.until}</span>
          <select value={until} onChange={(event) => setUntil(event.target.value)}>
            {hours.map((hour, place) => (
              <option key={hour} value={hour}>
                {place === hours.length - 1 ? words.midnight : clockOf(hour, locale)}
              </option>
            ))}
          </select>
        </label>
        <button className="button button--main" disabled={isBusy || !area}>
          {words.upHere}
        </button>
      </form>
      <h3 className="eyebrow">{words.orPosition}</h3>
      <p className="note">{words.positionNote}</p>
      <button
        type="button"
        className="button button--quiet"
        disabled={isBusy || position === "finding"}
        onClick={() => void sayFromPosition()}
      >
        {words.usePosition}
      </button>
      {position === "finding" && (
        <p className="note" role="status">
          {words.finding}
        </p>
      )}
      {position === "failed" && (
        <p className="note note--problem" role="alert">
          {words.noPosition}
        </p>
      )}
    </>
  );
}

/** Each full hour still to come today, ending with midnight. */
function hoursLeftToday(now: Date): string[] {
  const hours: string[] = [];
  const next = new Date(now);
  next.setHours(now.getHours() + 1, 0, 0, 0);
  while (true) {
    hours.push(next.toISOString());
    if (next.getHours() === 0) return hours;
    next.setHours(next.getHours() + 1);
  }
}
