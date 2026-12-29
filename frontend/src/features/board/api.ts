import { request } from "../../voice/http";

export type Kind = "film" | "book" | "outing" | "music";

/** The film or book itself, as a search finds it. */
export interface About {
  title: string;
  byline: string | null;
  year: number | null;
  picture: string | null;
}

export interface ItemInput extends About {
  kind: Kind;
  link: string | null;
  /** Only you see it. Otherwise everyone you're linked with does. */
  is_private: boolean;
  /** `want` is the watch list, and the reading list. */
  state: "want" | "done";
  rating: number | null;
  review: string | null;
  /** Music only: who it is for, such as "Dadi". Whoever sees the item sees this. */
  dedicated_to: string | null;
}

export interface Item extends ItemInput {
  id: string;
  /** When it went up on the board. */
  created_at: string;
}

export interface LinkedPerson {
  person_id: string;
  nickname: string;
}

/** When the two of you watch it together on Google Meet. */
export interface Watch {
  start: string;
  /** Null when neither of you has connected Google Calendar, which makes the link. */
  join_url: string | null;
}

export interface MyItem extends Item {
  /** Who would like to do it too. */
  me_too: (LinkedPerson & { watch: Watch | null })[];
}

/** Someone else's item, and who they are in your circle. */
export interface TheirItem extends Item, LinkedPerson {
  me_too: boolean;
  watch: Watch | null;
}

export interface Board {
  items: MyItem[];
  shared: TheirItem[];
  /** Who sees what you don't keep to yourself. */
  linked: LinkedPerson[];
}

const send = (method: string, item: ItemInput): RequestInit => ({
  method,
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(item),
});

export const loadBoard = () => request<Board>("/v1/board");
export const addItem = (item: ItemInput) => request<Item>("/v1/board", send("POST", item));
export const changeItem = (item: Item) => {
  const { kind, title, byline, year, picture, link, is_private, state, rating, review, dedicated_to } = item;
  const kept = { kind, title, byline, year, picture, link, is_private, state, rating, review, dedicated_to };
  return request<Item>(`/v1/board/${item.id}`, send("PUT", kept));
};
export const removeItem = (id: string) => request<void>(`/v1/board/${id}`, { method: "DELETE" });
export const sayMeToo = (id: string, on: boolean) =>
  request<void>(`/v1/board/${id}/me-too`, { method: on ? "PUT" : "DELETE" });
/** Your agent books a time that suits both, and puts it in both chats and calendars. */
export const watchTogether = (id: string, person_id: string) =>
  request<Watch>(`/v1/board/${id}/watch`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ person_id }),
  });
