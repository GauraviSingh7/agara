/** One visit to the demo: who you can be in it. Kept in this tab, and gone when the server restarts. */
import { request } from "../../voice/http";
import type { Session } from "../auth/session";

export interface DemoPerson {
  id: string;
  name: string;
}

const PEOPLE = "agara-visit-people";
const CURRENT = "agara-visit-person";

export function demoPeople(): DemoPerson[] {
  return JSON.parse(sessionStorage.getItem(PEOPLE) ?? "[]") as DemoPerson[];
}

/** Two at once, as React asks twice while developing, are one visit. */
let starting: Promise<void> | null = null;

function start(): Promise<void> {
  starting ??= request<{ people: DemoPerson[] }>("/v1/visit", { method: "POST" })
    .then(({ people }) => {
      sessionStorage.setItem(PEOPLE, JSON.stringify(people));
      sessionStorage.setItem(CURRENT, people[0]!.id);
    })
    .finally(() => {
      starting = null;
    });
  return starting;
}

/** The app for real accounts is a page of its own, so the browser opens it afresh. */
export const leaveDemo = () => window.location.assign("/");

/** Nobody signs in: opening the page starts a visit. */
export function visitSession(): Session {
  const current = () => sessionStorage.getItem(CURRENT);
  return {
    isDemo: true,
    isVisit: true,
    hasFailed: false,
    isSignedIn: async () => {
      if (!current()) await start();
      return true;
    },
    // Someone from this visit, or a new one with everything as it was at first.
    signIn: async (id) => (id ? sessionStorage.setItem(CURRENT, id) : start()),
    signOut: async () => {
      sessionStorage.removeItem(CURRENT);
      sessionStorage.removeItem(PEOPLE);
    },
    headers: async (): Promise<Record<string, string>> => {
      const id = current();
      return id ? { "X-Demo-User": id } : {};
    },
    onChange: () => () => {},
  };
}
