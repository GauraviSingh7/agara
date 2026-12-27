import { useWords, type Words } from "../../voice/words";
import type { PlaceOut } from "./api";

/** One line saying where. No place at all reads the same as one not decided yet. */
export function placeText(place: PlaceOut | null, nickname: string, words: Words): string {
  const meet = words.chat.meet;
  if (place?.kind === "my_home") return meet.yourHome;
  if (place?.kind === "their_home") return meet.theirHome(nickname);
  if (!place?.words) return meet.noPlace;
  // "near the station" already says where, so it does not take an "At" before it.
  if (place.kind === "near") return place.words.charAt(0).toUpperCase() + place.words.slice(1);
  return meet.at(place.words);
}

/** Where two people will meet, with a map where there is one. */
export function Place({ place, nickname }: { place: PlaceOut | null; nickname: string }) {
  const words = useWords();
  return (
    <p className="place">
      {placeText(place, nickname, words)}
      {place?.map_url && (
        <a
          className="place__map"
          href={place.map_url}
          target="_blank"
          rel="noreferrer"
          // A list of links should say which place each one opens.
          aria-label={words.chat.meet.mapOf(place.words ?? "")}
        >
          {words.chat.meet.map}
        </a>
      )}
    </p>
  );
}
