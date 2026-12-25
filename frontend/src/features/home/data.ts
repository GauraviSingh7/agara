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
  where: string;
  joinUrl: string | null;
}

export interface Reminder {
  id: string;
  title: string;
  when: string;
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

interface PersonRow {
  id: string;
  nickname: string;
}

/**
 * Only the people come from the server today. Reminders, notes, suggestions, recommendations and
 * memories have no endpoints yet, so they are placeholders here. When an endpoint arrives, it
 * replaces one field of this object and nothing in the screen changes.
 */
export async function loadHome(now: Date): Promise<Home> {
  const placeholder = placeholderHome(now);
  const rows = await request<PersonRow[]>("/v1/people").catch(() => null);
  if (!rows || rows.length === 0) return placeholder;
  return {
    ...placeholder,
    friends: rows.map((row) => ({
      id: row.id,
      name: row.nickname,
      nextCall: placeholder.call?.person === row.nickname ? placeholder.call.start : null,
    })),
  };
}

const at = (now: Date, days: number, hour: number): string => {
  const date = new Date(now);
  date.setDate(date.getDate() + days);
  date.setHours(hour, 0, 0, 0);
  return date.toISOString();
};

export function placeholderHome(now: Date): Home {
  const call: UpcomingCall = {
    person: "Riya",
    start: at(now, 1, 19),
    minutes: 20,
    where: "Google Meet",
    joinUrl: null,
  };
  return {
    friends: ["Kabir", "Meera", "Dadi", "Riya", "Nana", "Ajji"].map((name) => ({
      id: name.toLowerCase(),
      name,
      nextCall: name === call.person ? call.start : null,
    })),
    call,
    reminders: [
      { id: "r1", title: "Wish Meera a happy birthday", when: "Tomorrow" },
      { id: "r2", title: "Tell Riya about the new job", when: "On your call on Sunday" },
      { id: "r3", title: "Send Nana the wedding photos", when: "Monday" },
    ],
    suggestions: [{ id: "s1", title: "Ask Ajji for the pickle recipe", hint: "Next time you talk" }],
    notes: [
      { id: "n1", title: "Dadi likes calls after 5:00 pm", about: "About Dadi" },
      { id: "n2", title: "Kabir is learning the tabla", about: "About Kabir" },
    ],
    recommendations: [
      { id: "c1", kind: "film", title: "Pather Panchali", byline: "Satyajit Ray", year: 1955, from: "Nana", line: "Nana says to watch it together", tone: "ink" },
      { id: "c2", kind: "book", title: "The Guide", byline: "R. K. Narayan", year: 1958, from: "Dadi", line: "Dadi read it as a girl", tone: "rust" },
      { id: "c3", kind: "film", title: "The Lunchbox", byline: "Ritesh Batra", year: 2013, from: "Meera", line: "Meera cried at the ending", tone: "blue" },
      { id: "c4", kind: "film", title: "3 Idiots", byline: "Rajkumar Hirani", year: 2009, from: "Kabir", line: "Kabir wants a rewatch with you", tone: "red" },
      { id: "c5", kind: "book", title: "The Panchatantra", byline: "Vishnu Sharma", year: 1900, from: "Ajji", line: "Ajji told these at bedtime", tone: "rust" },
      { id: "c6", kind: "book", title: "The God of Small Things", byline: "Arundhati Roy", year: 1997, from: "Riya", line: "Riya is halfway through it", tone: "ink" },
      { id: "c7", kind: "film", title: "Taare Zameen Par", byline: "Aamir Khan", year: 2007, from: "Meera", line: "Meera thinks of you when it plays", tone: "blue" },
      { id: "c8", kind: "book", title: "Wings of Fire", byline: "A. P. J. Abdul Kalam", year: 1999, from: "Nana", line: "Nana gave you his copy", tone: "red" },
    ],
    memories: [
      { id: "m1", label: "Dadi", text: "She said the monsoon makes her miss the old house in Pune, and that she wants to hear about your new job before anyone else." },
      { id: "m2", label: "Kabir", text: "Kabir played his first full taal at the school function and would not stop smiling about it. Ask him to play it for you." },
      { id: "m3", label: "Meera", text: "Meera's birthday is tomorrow. Last year she liked the voice note more than the gift." },
      { id: "m4", label: "Nana", text: "Nana wants to watch Pather Panchali with you, and he remembers the exact cinema where he first saw it." },
      { id: "m5", label: "Ajji", text: "Ajji will give you the pickle recipe if you call before the mangoes are gone. She measures in handfuls." },
      { id: "m6", label: "Riya", text: "Riya starts her new job on Monday. She is nervous, and would like to hear that it will be fine." },
      { id: "m7", label: "Ritu", text: "Ritu moved to Pune in March. She does not like calling, but she answers voice notes within the hour." },
      { id: "m8", label: "Anand", text: "Anand reads before he sleeps, so mornings are better. He is on the third book of the series you lent him." },
    ],
  };
}
