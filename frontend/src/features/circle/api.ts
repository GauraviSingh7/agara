import { request } from "../../voice/http";
import type { Gender } from "../auth/api";

export type Rhythm = "daily" | "weekly" | "fortnightly" | "monthly";

export interface PersonDetails {
  nickname: string;
  /** What they read and hear. */
  language: string;
  gender: Gender | null;
  phone: string | null;
  /** Without it they are called, and never sent a link. */
  has_whatsapp: boolean;
  rhythm: Rhythm;
}

export type AddedPerson = PersonDetails & { id: string };

const send = (method: string, details: PersonDetails): RequestInit => ({
  method,
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(details),
});

/** Only the people you added yourself. */
export const listPeople = () => request<AddedPerson[]>("/v1/people");
export const addPerson = (details: PersonDetails) =>
  request<AddedPerson>("/v1/people", send("POST", details));
export const changePerson = (id: string, details: PersonDetails) =>
  request<AddedPerson>(`/v1/people/${id}`, send("PUT", details));
export const removePerson = (id: string) =>
  request<void>(`/v1/people/${id}`, { method: "DELETE" });
