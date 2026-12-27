import type { SuggestedPlace } from "./api";
import { type SuggestionWords, useSuggestionWords } from "./words";

/** One suggested place: its name, its kind, why it is shown, and a map. */
export function SuggestedDetails({ place }: { place: SuggestedPlace }) {
  const words = useSuggestionWords();
  const reasons = place.reasons.slice(0, 2).map((code) => reasonOf(code, place, words));
  return (
    <>
      <span className="suggestion__name">{place.name}</span>
      <span className="note">{words.kinds[place.kind]}</span>
      {reasons.map(
        (reason) =>
          reason && (
            <span key={reason} className="suggestion__reason">
              {reason}
            </span>
          ),
      )}
    </>
  );
}

export function MapLink({ place }: { place: SuggestedPlace }) {
  const words = useSuggestionWords();
  if (!place.map_url) return null;
  return (
    <a
      className="suggestion__map"
      href={place.map_url}
      target="_blank"
      rel="noreferrer"
      aria-label={words.mapOf(place.name)}
    >
      {words.map}
    </a>
  );
}

/** A code we don't know yet says nothing, rather than showing itself. */
function reasonOf(code: SuggestedPlace["reasons"][number], place: SuggestedPlace, words: SuggestionWords) {
  return code === "YOU_LIKE_KIND" ? words.likes[place.kind] : words.reasons[code];
}
