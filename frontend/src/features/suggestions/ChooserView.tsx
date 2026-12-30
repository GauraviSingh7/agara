import { useId, useState } from "react";
import { whenOf } from "../../voice/when";
import { useWords } from "../../voice/words";
import type { Run } from "../chat/AgentCard";
import { pickPlace, refusePlaces, type SuggestionsCard } from "./api";
import { FoundBy } from "./FoundBy";
import { PlaceLinks, SuggestedDetails } from "./Place";
import { useSuggestionWords } from "./words";

interface ChooserViewProps {
  card: SuggestionsCard;
  isBusy: boolean;
  run: Run;
}

/** The person asked: a place, then a time that works for it, then yes. Or one of three ways to say no. */
export function ChooserView({ card, isBusy, run }: ChooserViewProps) {
  const words = useSuggestionWords();
  const { locale } = useWords();
  const group = useId();
  const [placeId, setPlaceId] = useState<string | null>(null);
  const [start, setStart] = useState<string | null>(null);
  const [isAskingKind, setIsAskingKind] = useState(false);
  const times = card.times.filter((time) => placeId && time.place_ids.includes(placeId));
  // A time chosen for one place may not suit the next one.
  const chosen = times.find((time) => time.start === start)?.start;

  return (
    <>
      <h2 className="card__title">{words.theirTitle(card.nickname)}</h2>
      <fieldset className="choices">
        <legend>{words.whichPlace}</legend>
        {card.cards.map((place) => (
          <div key={place.place_id} className="suggestion">
            <label className="choice">
              <input
                type="radio"
                name={`${group}-place`}
                checked={placeId === place.place_id}
                onChange={() => setPlaceId(place.place_id)}
              />
              <span className="suggestion__body">
                <SuggestedDetails place={place} />
              </span>
            </label>
            <div className="suggestion__actions">
              <PlaceLinks place={place} />
            </div>
          </div>
        ))}
      </fieldset>
      <FoundBy />
      {placeId &&
        (times.length > 0 ? (
          <fieldset className="choices">
            <legend>{words.whichTime}</legend>
            {times.map((time) => (
              <label key={time.start} className="choice">
                <input
                  type="radio"
                  name={`${group}-time`}
                  checked={chosen === time.start}
                  onChange={() => setStart(time.start)}
                />
                <span>{whenOf(time.start, locale)}</span>
              </label>
            ))}
          </fieldset>
        ) : (
          <p className="note">{words.noTimes}</p>
        ))}
      <button
        type="button"
        className="button button--main"
        disabled={isBusy || !placeId || !chosen}
        onClick={() => run(() => pickPlace(card.set_id, placeId!, chosen!))}
      >
        {words.yes}
      </button>
      {isAskingKind ? (
        <div className="stack" role="group" aria-label={words.whichKind}>
          <p>{words.whichKind}</p>
          {card.cards.map((place) => (
            <button
              key={place.place_id}
              type="button"
              className="button button--quiet"
              disabled={isBusy}
              onClick={() =>
                run(() => refusePlaces(card.set_id, "not_this_kind", place.place_id))
              }
            >
              {words.kinds[place.kind]}
            </button>
          ))}
          <button type="button" className="button button--plain" onClick={() => setIsAskingKind(false)}>
            {words.back}
          </button>
        </div>
      ) : (
        <div className="card__choices">
          <button
            type="button"
            className="button button--plain button--inline"
            disabled={isBusy}
            onClick={() => run(() => refusePlaces(card.set_id, "none_of_these"))}
          >
            {words.none}
          </button>
          <button
            type="button"
            className="button button--plain button--inline"
            disabled={isBusy}
            onClick={() => setIsAskingKind(true)}
          >
            {words.notKind}
          </button>
          <button
            type="button"
            className="button button--plain button--inline"
            disabled={isBusy}
            onClick={() => run(() => refusePlaces(card.set_id, "not_now"))}
          >
            {words.notNow}
          </button>
        </div>
      )}
    </>
  );
}
