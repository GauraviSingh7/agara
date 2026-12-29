import type { LinkedCard } from "./api";
import { useLinkWords } from "./words";

/** Someone answered your invite, and that linked you. */
export function LinkedNote({ card }: { card: LinkedCard }) {
  const words = useLinkWords();
  return <h2 className="card__title">{words.linkedNote(card.nickname)}</h2>;
}
