import { request } from "../../voice/http";
import { CHAT_PATH, type Message } from "../chat/api";

/** Places suggested for two people to meet at, and each person's own tastes. */

export const KINDS = [
  "cafe",
  "meal",
  "street_food",
  "park_walk",
  "heritage",
  "museum_or_show",
  "film",
  "market",
] as const;
export type Kind = (typeof KINDS)[number];

export const NEEDS = ["veg", "jain", "halal", "step_free", "seating"] as const;
export type Need = (typeof NEEDS)[number];

export type Reason = "YOU_LIKE_KIND" | "OCCASION" | "QUIET" | "OUTDOORS" | "TIME_FITS";

export interface SuggestedPlace {
  place_id: string;
  name: string;
  area: string;
  kind: Kind;
  /** Always about the person looking and the place, never about the other person. */
  reasons: Reason[];
  map_url: string | null;
  /** The web page it was found on, and that page's host name. Both come from the web. */
  source_url: string;
  source: string;
  /** Opening hours as some page lists them, never a promise. */
  hours_listed: string | null;
  /** Nobody could tell its hours. */
  check_first: boolean;
}

export interface SuggestionsCard {
  kind: "suggestions";
  set_id: string;
  nickname: string;
  mine: boolean;
  state: "made" | "sent" | "answered" | "expired";
  cards: SuggestedPlace[];
  /** Empty until it is sent. */
  times: { start: string; place_ids: string[] }[];
  agreed: boolean | null;
  place_name: string | null;
  chosen_start: string | null;
  /** The person looking has not said what they like yet. */
  asks_tastes: boolean;
}

export type Refusal = "none_of_these" | "not_this_kind" | "not_now";

export interface Tastes {
  favourites: Kind[];
  crossed: Kind | null;
  needs: Need[];
  /** 0 free, up to 3 for no limit. */
  price_ceiling: 0 | 1 | 2 | 3;
  home_area: string | null;
  city: string | null;
}

/** Where someone usually is, as they typed it. Only they ever see it. */
export type HomeArea = Pick<Tastes, "home_area" | "city">;

const send = <T>(path: string, method: "POST" | "PUT" | "PATCH", body: unknown) =>
  request<T>(path, {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });

export const suggestPlaces = (messageId: string) =>
  request<Message>(`${CHAT_PATH}/${messageId}/suggest`, { method: "POST" });

/** The asker's yes. Nothing reaches the other person before it. */
export const sendSuggestions = (setId: string, crossOut: string | null) =>
  send<SuggestionsCard>(`/v1/suggestions/${setId}/send`, "POST", { cross_out: crossOut });

export const pickPlace = (setId: string, placeId: string, start: string) =>
  send<SuggestionsCard>(`/v1/suggestions/${setId}/pick`, "POST", { place_id: placeId, start });

export const refusePlaces = (setId: string, answer: Refusal, placeId: string | null = null) =>
  send<SuggestionsCard>(`/v1/suggestions/${setId}/refuse`, "POST", { answer, place_id: placeId });

export const getTastes = () => request<Tastes & { set: boolean }>("/v1/tastes");

export const saveTastes = (tastes: Tastes) =>
  send<Tastes & { set: boolean }>("/v1/tastes", "PUT", tastes);

/** Changes the area and city alone, and leaves the rest of what they like as it was. */
export const saveArea = (area: HomeArea) => send<unknown>("/v1/tastes/area", "PATCH", area);
