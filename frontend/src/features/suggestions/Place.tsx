import type { SuggestedPlace } from "./api";
import { type SuggestionWords, useSuggestionWords } from "./words";

/** One suggested place: its name, what and where it is, when it opens, and why it is shown. */
export function SuggestedDetails({ place }: { place: SuggestedPlace }) {
  const words = useSuggestionWords();
  const reasons = place.reasons.slice(0, 2).map((code) => reasonOf(code, place, words));
  return (
    <>
      <span className="suggestion__name">{place.name}</span>
      <span className="note">{[words.kinds[place.kind], place.area].filter(Boolean).join(" · ")}</span>
      <Opening place={place} />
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

/** What the web says about its hours, and a nudge to check where nobody could tell. */
export function Opening({ place }: { place: SuggestedPlace }) {
  const words = useSuggestionWords();
  return (
    <>
      {place.hours_listed && (
        <span className="suggestion__reason">{words.listed(place.hours_listed)}</span>
      )}
      {place.check_first && <span className="suggestion__reason">{words.checkFirst}</span>}
    </>
  );
}

/** Where to see it for yourself. Kept outside a radio's label, so a tap opens and chooses nothing. */
export function PlaceLinks({ place }: { place: SuggestedPlace }) {
  return (
    <span className="suggestion__links">
      <SourceLink place={place} />
      <MapLink place={place} />
    </span>
  );
}

/** The address was found on the web, so only a secure web page is ever linked. */
function SourceLink({ place }: { place: SuggestedPlace }) {
  const words = useSuggestionWords();
  if (!place.source_url?.startsWith("https://")) return null;
  return (
    <a
      className="suggestion__map"
      href={place.source_url}
      target="_blank"
      rel="noreferrer nofollow"
      aria-label={words.seenOnOf(place.source, place.name)}
    >
      {words.seenOn(place.source)}
    </a>
  );
}

function MapLink({ place }: { place: SuggestedPlace }) {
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
