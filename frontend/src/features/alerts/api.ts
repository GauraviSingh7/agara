import { request } from "../../voice/http";

/** One line in the bell. `nickname` is the person as you know them. */
export interface Alert {
  id: string;
  kind: "linked" | "board" | "reply" | "agreed" | "moved" | "cancelled" | "talked" | "weekly";
  nickname: string;
  person_id: string;
  /** The board item's name, for "board". */
  title: string | null;
  /** The card in the chat that goes with it. The bell opens the chat there. */
  message_id?: string | null;
  created_at: string;
  is_read: boolean;
}

export interface Alerts {
  unread: number;
  items: Alert[];
}

export const NO_ALERTS: Alerts = { unread: 0, items: [] };

export async function getAlerts(): Promise<Alerts> {
  const found = await request<Partial<Alerts> | null>("/v1/alerts");
  // Anything else, as from a server that has no bell yet, is an empty one.
  return Array.isArray(found?.items) ? { unread: found.unread ?? 0, items: found.items } : NO_ALERTS;
}

export const readAlerts = () => request<void>("/v1/alerts/read", { method: "POST" });
