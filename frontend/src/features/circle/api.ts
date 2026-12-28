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

/** Someone from your Google Contacts, held for ten minutes while you tick who to add. */
export interface Contact {
  id: string;
  name: string;
  phone: string | null;
}

export interface Imported {
  added: AddedPerson[];
  skipped: { name: string; why: string }[];
  /** Added, but without their number, as it had no country code. */
  without_number: string[];
}

/** Where to send the browser, to let Agara read your contacts once. */
export const connectContacts = () =>
  request<{ url: string }>("/v1/contacts/connect", { method: "POST" });
export const heldContacts = () => request<{ contacts: Contact[] }>("/v1/contacts");
/** `languages` is what each person reads and hears, by contact id. `language` is for the rest. */
export const addContacts = (ids: string[], language: string, languages: Record<string, string>) =>
  request<Imported>("/v1/contacts/add", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ids, language, languages }),
  });
