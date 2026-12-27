import { type FormEvent, useState } from "react";
import "./suggestions.css";
import type { Run } from "../chat/AgentCard";
import type { PlanCard } from "../chat/api";
import { AreaFields } from "./AreaFields";
import { type HomeArea, saveArea, suggestPlaces } from "./api";
import { useSuggestionWords } from "./words";

interface PlaceFinderProps {
  messageId: string;
  card: PlanCard;
  /** They have typed a place of their own, so there is nothing left to find. */
  hasTypedPlace: boolean;
  isBusy: boolean;
  run: Run;
}

/** "Find us a place" on a plan, and how the search stands. */
export function PlaceFinder({ messageId, card, hasTypedPlace, isBusy, run }: PlaceFinderProps) {
  const words = useSuggestionWords();
  const [isAsking, setIsAsking] = useState(false);
  // Also after a search that found nothing, as another try may.
  const isOffered = card.can_suggest && card.places !== "looking" && !hasTypedPlace;
  let news = "";
  if (card.places === "looking") news = words.looking;
  else if (card.places === "none" && !hasTypedPlace) news = words.foundNone;

  return (
    <div className="finder">
      {isOffered &&
        (isAsking && card.needs_area ? (
          <AreaQuestion
            isBusy={isBusy}
            onBack={() => setIsAsking(false)}
            onSave={(area) =>
              run(async () => {
                await saveArea(area);
                await suggestPlaces(messageId);
              })
            }
          />
        ) : (
          <button
            type="button"
            className="button button--quiet"
            disabled={isBusy}
            onClick={() =>
              card.needs_area ? setIsAsking(true) : run(() => suggestPlaces(messageId))
            }
          >
            {card.places === "none" ? words.tryAgain : words.findPlace}
          </button>
        ))}
      {/* Always there, so that it is heard when it fills. */}
      <p className="note" role="status">
        {news}
      </p>
    </div>
  );
}

interface AreaQuestionProps {
  isBusy: boolean;
  onSave: (area: HomeArea) => void;
  onBack: () => void;
}

/** Asked right on the card the first time, since a search has to start somewhere. */
function AreaQuestion({ isBusy, onSave, onBack }: AreaQuestionProps) {
  const words = useSuggestionWords().area;
  const [typed, setTyped] = useState<HomeArea>({ home_area: "", city: "" });

  const submit = (event: FormEvent) => {
    event.preventDefault();
    onSave({ home_area: typed.home_area?.trim() ?? "", city: typed.city?.trim() ?? "" });
  };

  return (
    <form className="stack" aria-label={words.question} onSubmit={submit}>
      <p>{words.question}</p>
      <AreaFields
        value={typed}
        isRequired
        isFocused
        onChange={(changes) => setTyped((before) => ({ ...before, ...changes }))}
      />
      <button type="submit" className="button button--quiet" disabled={isBusy}>
        {words.find}
      </button>
      <button type="button" className="button button--plain" onClick={onBack}>
        {words.back}
      </button>
    </form>
  );
}
