import { request } from "../../voice/http";

/** What the home screen shows, and the one place that decides where it comes from. */

export interface Friend {
  id: string;
  name: string;
  /** ISO time of the next call with them, if one is planned. */
  nextCall: string | null;
}

export interface UpcomingCall {
  person: string;
  start: string;
  minutes: number;
  way: "meet" | "phone";
  /** On the phone, the one who asked is the one who rings. */
  isMine: boolean;
  joinUrl: string | null;
}

export interface Reminder {
  id: string;
  title: string;
  /** ISO time, or null for one that waits on the list. */
  at: string | null;
}

export interface Suggestion {
  id: string;
  title: string;
  hint: string;
}

export interface Note {
  id: string;
  title: string;
  about: string;
}

export type CoverTone = "rust" | "blue" | "red" | "ink";

export interface Recommendation {
  id: string;
  kind: "book" | "film";
  title: string;
  byline: string;
  year: number;
  /** Who suggested it, so a call with them is one tap away. */
  from: string;
  line: string;
  tone: CoverTone;
}

export interface MemoryFile {
  id: string;
  label: string;
  text: string;
}

export interface Home {
  friends: Friend[];
  call: UpcomingCall | null;
  reminders: Reminder[];
  suggestions: Suggestion[];
  notes: Note[];
  recommendations: Recommendation[];
  memories: MemoryFile[];
}

interface HomeRow {
  people: { id: string; nickname: string; next_call: string | null }[];
  next_call: {
    nickname: string;
    start: string;
    minutes: number;
    way: "meet" | "phone";
    is_mine: boolean;
    join_url: string | null;
  } | null;
  reminders: { id: string; what: string; at: string | null }[];
}

/**
 * Suggestions, notes, recommendations and memories have no data behind them yet. They stay empty,
 * and the screen leaves them out, so nobody ever reads something made up about their own family.
 * When one arrives, it replaces one field here and nothing in the screen changes.
 */
export async function loadHome(): Promise<Home> {
  const { people, next_call, reminders } = await request<HomeRow>("/v1/home");
  return {
    friends: people.map((row) => ({ id: row.id, name: row.nickname, nextCall: row.next_call })),
    call: next_call && {
      person: next_call.nickname,
      start: next_call.start,
      minutes: next_call.minutes,
      way: next_call.way,
      isMine: next_call.is_mine,
      joinUrl: next_call.join_url,
    },
    reminders: reminders.map((row) => ({ id: row.id, title: row.what, at: row.at })),
    suggestions: [],
    notes: [],
    recommendations: [],
    memories: [],
  };
}

export const finishReminder = (id: string) =>
  request<void>(`/v1/reminders/${id}/done`, { method: "POST" });
