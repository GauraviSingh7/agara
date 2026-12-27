import { useSuggestionWords } from "./words";

/** Said under every list of places: where they came from, and that they are still to be checked. */
export function FoundBy() {
  return <p className="note suggestion__found">{useSuggestionWords().foundBy}</p>;
}
