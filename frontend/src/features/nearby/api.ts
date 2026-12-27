import { request } from "../../voice/http";

/** "Up for a plan?", between two people who each switched it on. */

export interface NearbyState {
  on: boolean;
  /** Until when your own press lasts. */
  pressed_until: string | null;
  can_press: boolean;
  /** A day, as "2026-12-29", when your limit allows another press. */
  press_again_on: string | null;
}

/** The card both get in the chat when they match. It says nothing about where. */
export interface NearbyCard {
  kind: "nearby";
  nickname: string;
  person_id: string;
}

/** A known area, or a map cell. There is nowhere to put a position. */
export type PressPlace = { area: string } | { cell: string };

export interface Area {
  id: string;
  name: string;
}

export const listAreas = () => request<Area[]>("/v1/places/areas");

const path = (personId: string) => `/v1/nearby/${personId}`;

const send = <T>(url: string, method: "POST" | "PUT", body: unknown) =>
  request<T>(url, {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });

export const getNearby = (personId: string) => request<NearbyState>(path(personId));

export const switchOn = (personId: string) =>
  send<NearbyState>(path(personId), "PUT", { adult: true });

export const switchOff = (personId: string) =>
  request<void>(path(personId), { method: "DELETE" });

export const press = (personId: string, place: PressPlace, until: string) =>
  send<{ matched: boolean; line: string }>(`${path(personId)}/press`, "POST", { ...place, until });

export const stopPress = (personId: string) =>
  request<void>(`${path(personId)}/press`, { method: "DELETE" });
