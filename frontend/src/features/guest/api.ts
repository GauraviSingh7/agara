import { request } from "../../voice/http";
import type { PlaceOut, Way } from "../chat/api";
import { dropWaiting } from "../../voice/outbox";
import type { ThoughtView } from "../../voice/thought";

/** The question that came with the thought: when can we talk, or meet? */
export interface GuestMoment {
  minutes: number;
  way: Way;
  /** Only for in_person, from her side: "my_home" is her own. */
  place: PlaceOut | null;
  /** Times still on offer. Empty once it is settled, or once they have all passed. */
  options: string[];
  chosen_start: string | null;
  none_suited: boolean;
  join_url: string | null;
}

export interface GuestThought extends ThoughtView {
  from_name: string;
  from_photo_url: string | null;
  /** Only when the sender chose to share it on this link. */
  from_phone: string | null;
  nickname: string;
  listener_language: string;
  /** For the page around the words, which may have been sent in another language this once. */
  page_language: string;
  sent_at: string;
  replied: boolean;
  moment: GuestMoment | null;
}

export const openThought = (token: string) =>
  request<GuestThought>(`/v1/guest/${encodeURIComponent(token)}`);

/** Chooses a time, or null when none of them suits. Answers with how things stand now. */
export const answerTime = (token: string, start: string | null) =>
  request<GuestMoment>(`/v1/guest/${encodeURIComponent(token)}/time`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ start }),
  });

/** Takes back everything answered here. It also works once the link has expired. */
export async function deleteReplies(token: string): Promise<void> {
  // First what is still on this phone, or it would be sent after all.
  await dropWaiting(replyPath(token));
  await request<void>(replyPath(token), { method: "DELETE" });
}

export const replyPath = (token: string) => `/v1/guest/${encodeURIComponent(token)}/reply`;
