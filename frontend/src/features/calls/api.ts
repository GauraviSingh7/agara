import { request } from "../../voice/http";

/** Tells the server who was rung, so the chat can ask "Did you two talk?" afterwards.
 * Kept alive, because the phone leaves the page for its dialler at once. */
export const startCall = (personId: string, nudgeId: string | null) =>
  request<{ call_id: string; link: string }>("/v1/calls", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ person_id: personId, nudge_id: nudgeId }),
    keepalive: true,
  });

/** Until when you are free, or null if the server can't be sure. */
export const getFreeUntil = () => request<{ free_until: string | null }>("/v1/calls/free-until");
