import type { NearbyCard } from "./api";
import { useNearbyWords } from "./words";

/** Both are up for a plan. "Plan something" only fills the message box; nothing is sent by it. */
export function NearbyCardView({
  card,
  onDraft,
}: {
  card: NearbyCard;
  onDraft: (line: string) => void;
}) {
  const words = useNearbyWords();
  return (
    <>
      <h2 className="card__title">{words.card(card.nickname)}</h2>
      <button
        type="button"
        className="button button--main"
        onClick={() => onDraft(words.planLine(card.nickname))}
      >
        {words.plan}
      </button>
    </>
  );
}
