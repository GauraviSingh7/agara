import { useState } from "react";
import { useWords } from "../../voice/words";
import type { PlanCard } from "./api";
import { Place } from "./Place";

interface PlanPlaceProps {
  card: PlanCard;
  /** What they have typed. Null while the place is as the agent read it. */
  typed: string | null;
  onType: (typed: string | null) => void;
}

/** The place on a plan, and one field to type it or put it right before the yes. */
export function PlanPlace({ card, typed, onType }: PlanPlaceProps) {
  const words = useWords().chat.meet;
  const [isOpen, setIsOpen] = useState(false);
  return (
    <div className="stack">
      {typed === null && <Place place={card.place} nickname={card.nickname} />}
      {isOpen ? (
        <>
          <label className="stack">
            <span>{words.placeLabel}</span>
            <input
              className="composer__input"
              // Opening the field is a tap made in order to type.
              autoFocus
              maxLength={60}
              value={typed ?? card.place?.words ?? ""}
              onChange={(event) => onType(event.target.value)}
            />
          </label>
          <p className="note">{words.placeHint}</p>
          <button
            type="button"
            className="button button--plain"
            onClick={() => {
              onType(null);
              setIsOpen(false);
            }}
          >
            {words.keepPlace}
          </button>
        </>
      ) : (
        <button type="button" className="button button--plain" onClick={() => setIsOpen(true)}>
          {card.place && card.place.kind !== "open" ? words.changePlace : words.addPlace}
        </button>
      )}
    </div>
  );
}
