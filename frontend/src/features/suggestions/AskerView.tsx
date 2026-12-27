import { useState } from "react";
import type { Run } from "../chat/AgentCard";
import { sendSuggestions, type SuggestionsCard } from "./api";
import { FoundBy } from "./FoundBy";
import { PlaceLinks, SuggestedDetails } from "./Place";
import { useSuggestionWords } from "./words";

interface AskerViewProps {
  card: SuggestionsCard;
  isBusy: boolean;
  run: Run;
}

/** Before anything is sent: up to three places, one of which may be crossed out, and the yes. */
export function AskerView({ card, isBusy, run }: AskerViewProps) {
  const words = useSuggestionWords();
  const [crossed, setCrossed] = useState<string | null>(null);
  // With two or fewer there is nothing to spare.
  const canCross = card.cards.length === 3;
  const crossedPlace = card.cards.find((place) => place.place_id === crossed);
  return (
    <>
      <h2 className="card__title">{words.title(card.nickname)}</h2>
      {canCross && <p className="note">{words.crossHint}</p>}
      <ul className="suggestions">
        {card.cards.map((place) => {
          const isCrossed = place.place_id === crossed;
          return (
            <li key={place.place_id} className="suggestion">
              <div className={isCrossed ? "suggestion__body suggestion__body--crossed" : "suggestion__body"}>
                <SuggestedDetails place={place} />
              </div>
              <div className="suggestion__actions">
                <PlaceLinks place={place} />
                {canCross && (
                  // One button that changes what it says, so the keyboard stays where it was.
                  <button
                    type="button"
                    className="button button--plain button--inline"
                    aria-label={(isCrossed ? words.uncrossOf : words.crossOf)(place.name)}
                    disabled={isBusy}
                    onClick={() => setCrossed(isCrossed ? null : place.place_id)}
                  >
                    {isCrossed ? words.uncross : words.cross}
                  </button>
                )}
              </div>
            </li>
          );
        })}
      </ul>
      <FoundBy />
      {canCross && (
        // A line through the name says nothing to a screen reader, so it is also said.
        <p className="sr-only" role="status">
          {crossedPlace ? words.crossed(crossedPlace.name) : words.noneCrossed}
        </p>
      )}
      <button
        type="button"
        className="button button--main"
        disabled={isBusy}
        onClick={() => run(() => sendSuggestions(card.set_id, crossed))}
      >
        {words.ask(card.nickname)}
      </button>
      <p className="note">{words.nothingSent(card.nickname)}</p>
    </>
  );
}
