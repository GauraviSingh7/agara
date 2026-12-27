import { useState } from "react";
import { switchOn } from "./api";
import type { Act } from "./Nearby";
import { useNearbyWords } from "./words";

interface SwitchOnProps {
  personId: string;
  name: string;
  isBusy: boolean;
  act: Act;
}

/** What a match gives away is said before it is switched on, not after. */
export function SwitchOn({ personId, name, isBusy, act }: SwitchOnProps) {
  const words = useNearbyWords();
  const [isAdult, setIsAdult] = useState(false);
  return (
    <>
      <p>{words.intro(name)}</p>
      <h3 className="eyebrow">{words.beforeTitle}</h3>
      <ul className="nearby__points">
        <li>{words.sameArea}</li>
        <li>{words.timing(name)}</li>
      </ul>
      <label className="check">
        <input type="checkbox" checked={isAdult} onChange={() => setIsAdult(!isAdult)} />
        <span>{words.adult}</span>
      </label>
      <button
        type="button"
        className="button button--main"
        disabled={isBusy || !isAdult}
        onClick={() => void act(() => switchOn(personId))}
      >
        {words.switchOn}
      </button>
    </>
  );
}
