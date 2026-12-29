import { request } from "../../voice/http";

/**
 * How things stand with one of your people. `invited`: nobody has answered yet. An answer links you
 * at once, so `answered` and `waiting` are only for invites answered before that: `answered`, you
 * say whether it was them; `waiting`, you answered theirs, and they have not said yes yet.
 */
/** In the chat of the one who sent the invite: who answered it, as they know them. */
export interface LinkedCard {
  kind: "linked";
  nickname: string;
  person_id: string;
}

export interface LinkState {
  person_id: string;
  nickname: string;
  state: "invited" | "answered" | "waiting" | "linked";
  answered_name: string | null;
  invite_id: string | null;
}

export interface Invite {
  url: string;
  whatsapp_url: string;
  expires_at: string;
}

const post = (body: unknown): RequestInit => ({
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

export const listLinks = () => request<LinkState[]>("/v1/links");
export const makeInvite = (personId: string) =>
  request<Invite>(`/v1/people/${personId}/invite`, { method: "POST" });
export const confirmLink = (personId: string, inviteId: string) =>
  request<void>(`/v1/people/${personId}/link`, post({ invite_id: inviteId }));
/** Unlinks, takes an invite back, or says that it was not them. */
export const undoLink = (personId: string) =>
  request<void>(`/v1/people/${personId}/link`, { method: "DELETE" });

export const lookAtInvite = (token: string) =>
  request<{ name: string }>("/v1/links/look", post({ token }));
/** `who` is the sender in your own circle: someone already there, or a name to add them by. */
export const answerInvite = (token: string, who: { person_id: string } | { nickname: string }) =>
  request<void>("/v1/links/answer", post({ token, ...who }));
