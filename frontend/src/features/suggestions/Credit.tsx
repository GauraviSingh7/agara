import { useSuggestionWords } from "./words";

/** The licence asks for this wherever places from our list are shown. */
export function Credit() {
  const words = useSuggestionWords();
  return (
    <p className="note suggestion__credit">
      {words.creditBefore}
      <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">
        OpenStreetMap
      </a>
      {words.creditAfter}
    </p>
  );
}
