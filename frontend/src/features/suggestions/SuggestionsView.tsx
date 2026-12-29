import { base } from "../../voice/base";
import { useState } from "react";
import "./suggestions.css";
import { whenOf } from "../../voice/when";
import { useWords } from "../../voice/words";
import type { Run } from "../chat/AgentCard";
import { sayYes } from "../chat/api";
import type { SuggestionsCard } from "./api";
import { AskerView } from "./AskerView";
import { ChooserView } from "./ChooserView";
import { FoundBy } from "./FoundBy";
import { Opening, PlaceLinks, SuggestedDetails } from "./Place";
import { useSuggestionWords } from "./words";

interface SuggestionsViewProps {
  messageId: string;
  card: SuggestionsCard;
  isBusy: boolean;
  run: Run;
}

/** Places for two people to meet, from being made until it is answered. */
export function SuggestionsView({ messageId, card, isBusy, run }: SuggestionsViewProps) {
  const words = useSuggestionWords();
  const { locale } = useWords();
  const isOpen = card.state === "made" || card.state === "sent";

  if (card.agreed) {
    const place = card.cards.find((one) => one.name === card.place_name);
    return (
      <>
        <h2 className="card__title">{words.agreed(card.nickname)}</h2>
        {card.chosen_start && <p className="agreed__time">{whenOf(card.chosen_start, locale)}</p>}
        {card.place_name && <p className="place">{card.place_name}</p>}
        {place && (
          <>
            <div className="suggestion__body">
              <Opening place={place} />
            </div>
            <PlaceLinks place={place} />
            <FoundBy />
          </>
        )}
      </>
    );
  }
  // A "no" is only ever "no". The reason is the other person's own.
  if (card.agreed === false) {
    return (
      <>
        <h2 className="card__title">
          {(card.mine ? words.declined : words.youDeclined)(card.nickname)}
        </h2>
        <p className="note">{words.orCall}</p>
      </>
    );
  }
  if (!isOpen) {
    return (
      <>
        <h2 className="card__title">{words.expired}</h2>
        <p className="note">{words.orCall}</p>
      </>
    );
  }

  return (
    <>
      {card.mine && card.state === "made" && <AskerView card={card} isBusy={isBusy} run={run} />}
      {card.mine && card.state === "sent" && (
        <>
          <h2 className="card__title">{words.sent(card.nickname)}</h2>
          <ul className="suggestions">
            {card.cards.map((place) => (
              <li key={place.place_id} className="suggestion">
                <div className="suggestion__body">
                  <SuggestedDetails place={place} />
                </div>
                <div className="suggestion__actions">
                  <PlaceLinks place={place} />
                </div>
              </li>
            ))}
          </ul>
          <FoundBy />
          <p>{words.sentBody}</p>
        </>
      )}
      {!card.mine && <ChooserView card={card} isBusy={isBusy} run={run} />}
      <WhyNot />
      {card.asks_tastes && (
        <a href={`${base()}/settings#tastes`} className="suggestion__tastes">
          {words.tellTastes}
        </a>
      )}
      {/* Always the last choice. The asker can turn the plan into a call while nothing is sent. */}
      {card.mine && card.state === "made" ? (
        <button
          type="button"
          className="button button--quiet"
          disabled={isBusy}
          onClick={() => run(() => sayYes(messageId, null, { as_call: true }))}
        >
          {words.orCall}
        </button>
      ) : (
        <p className="note">{words.orCall}</p>
      )}
    </>
  );
}

/** One answer for every place, so that nobody learns why one was left out. */
function WhyNot() {
  const words = useSuggestionWords();
  const [isShown, setIsShown] = useState(false);
  return (
    <div>
      <button
        type="button"
        className="button button--plain button--inline suggestion__why"
        aria-expanded={isShown}
        onClick={() => setIsShown(!isShown)}
      >
        {words.whyNot}
      </button>
      {isShown && <p className="note">{words.notBest}</p>}
    </div>
  );
}
