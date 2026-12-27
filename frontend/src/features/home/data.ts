import { request } from "../../voice/http";
import type { Kind as ThoughtKind } from "../../voice/thought";
import { listMessages, type Message, type PlaceOut, type Repeats, type Way } from "../chat/api";
import { listPeople } from "../circle/api";
import { showSamples } from "./samples";

/** What the home screen shows, and the one place that decides where it comes from. */

export interface Friend {
  id: string;
  name: string;
  /** ISO time of the next call with them, if one is planned. */
  nextCall: string | null;
  /** That time is for meeting in person. */
  isMeeting?: boolean;
  /** They use the app and are linked with you. */
  hasApp?: boolean;
  /** You added them yourself, so you can change or remove them. */
  canEdit?: boolean;
}

export interface UpcomingCall {
  person: string;
  start: string;
  minutes: number;
  way: Way;
  /** Where to meet. Null unless it is in person. */
  place: PlaceOut | null;
  /** On the phone, the one who asked is the one who rings. */
  isMine: boolean;
  joinUrl: string | null;
  momentId: string;
  /** The asker's agent asks again each week, until someone stops it. */
  isWeekly: boolean;
}

export interface Reminder {
  id: string;
  title: string;
  /** ISO time, or null for one that waits on the list. */
  at: string | null;
  /** How often it comes back. Null for once. */
  repeats: Repeats | null;
}

/**
 * Something that happened, or that needs you, shown in the updates list. These come from your chat and
 * from your agent's nudges, so they are real.
 */
export type Update = { /** It is about meeting in person, not a call. */ isMeeting?: boolean } & (
  | { id: string; kind: "nudge"; person: string; reason: string }
  | { id: string; kind: "request"; person: string; minutes: number }
  | { id: string; kind: "thought"; what: ThoughtKind; person: string }
  | { id: string; kind: "moved"; person: string; start: string | null }
  | { id: string; kind: "cancelled"; person: string; start: string | null }
  | { id: string; kind: "dropped"; person: string; start: string }
  /** After a call, the agent is waiting to hear whether they talked. */
  | { id: string; kind: "talked"; person: string }
  /** A call that repeats each week is up again, and needs planning. */
  | { id: string; kind: "weekly"; person: string }
);

/** When someone is free, to glance at before asking them. */
export interface Availability {
  id: string;
  person: string;
  windows: { start: string; end: string }[];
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
  /** The agent really keeps it, so it can be told to forget it. */
  canForget?: boolean;
}

export interface Home {
  friends: Friend[];
  call: UpcomingCall | null;
  reminders: Reminder[];
  updates: Update[];
  availability: Availability[];
  notes: Note[];
  recommendations: Recommendation[];
  memories: MemoryFile[];
}

interface HomeRow {
  people: { id: string; nickname: string; next_call: string | null; has_app?: boolean }[];
  next_call: {
    moment_id: string;
    nickname: string;
    start: string;
    minutes: number;
    way: Way;
    place: PlaceOut | null;
    is_mine: boolean;
    join_url: string | null;
  } | null;
  reminders: { id: string; what: string; at: string | null }[];
}

interface NudgeRow {
  id: string;
  person_name: string;
  reason: string;
  state: "pending" | "opened" | "acted" | "dismissed";
}

/**
 * Your people, your next call and your reminders come from /v1/home. Updates are your agent's nudges and
 * what has come in from others in your chat, followed by a few sample ones.
 *
 * Some things have no endpoint yet, so they are PLACEHOLDERS, invented so the screens can be seen and
 * used, unless `showSamples()` says not to: other people's free times (the post-it wall), notes, recommendations (Explore), memories
 * (Memories, after the real ones) and the samples at the end of the updates. Each is made by one
 * function below and set by one line here. When an endpoint exists, that line reads it instead,
 * the function goes, and nothing in the screens changes.
 *
 * Only /v1/home is needed. If the nudges or the chat cannot be read, there are just the samples.
 */
export async function loadHome(): Promise<Home> {
  const [{ people, next_call, reminders }, nudges, messages, added] = await Promise.all([
    request<HomeRow>("/v1/home"),
    request<NudgeRow[]>("/v1/nudges").catch(() => []),
    listMessages().catch(() => [] as Message[]),
    // Without it nobody can be edited for now, and everything else still works.
    listPeople().catch(() => []),
  ]);
  const known = knownFrom(messages);
  const kept = known.memories;
  const samples = showSamples();
  const own = new Set(added.map((person) => person.id));
  return {
    friends: people.map((row) => ({
      id: row.id,
      name: row.nickname,
      nextCall: row.next_call,
      hasApp: row.has_app,
      canEdit: own.has(row.id),
      // The people rows do not say how, so the next thing planned and the chat are asked.
      isMeeting:
        row.next_call !== null &&
        ((next_call?.way === "in_person" &&
          next_call.nickname === row.nickname &&
          next_call.start === row.next_call) ||
          known.meetings.has(meetingKey(row.nickname, row.next_call))),
    })),
    call: next_call && {
      person: next_call.nickname,
      start: next_call.start,
      minutes: next_call.minutes,
      way: next_call.way,
      place: next_call.place,
      isMine: next_call.is_mine,
      joinUrl: next_call.join_url,
      momentId: next_call.moment_id,
      isWeekly: known.weekly.has(next_call.moment_id),
    },
    reminders: reminders.map((row) => ({
      id: row.id,
      title: row.what,
      at: row.at,
      repeats: known.repeats.get(row.id) ?? null,
    })),
    updates: [
      ...nudges
        .filter((nudge) => nudge.state === "pending" || nudge.state === "opened")
        .map((nudge): Update => ({ id: nudge.id, kind: "nudge", person: nudge.person_name, reason: nudge.reason })),
      ...updatesFrom(messages),
      // Samples, after the real ones, until there is enough to fill the panel.
      ...(samples ? placeholderUpdates() : []),
    ],
    availability: samples ? placeholderAvailability(new Date()) : [],
    notes: samples ? placeholderNotes() : [],
    recommendations: samples ? placeholderRecommendations() : [],
    // What the agent really keeps comes first, and can be forgotten. The placeholders follow.
    memories: [...kept, ...(samples ? placeholderMemories() : [])],
  };
}

export const finishReminder = (id: string) =>
  request<void>(`/v1/reminders/${id}/done`, { method: "POST" });

/**
 * What the chat knows that /v1/home does not say: how often each reminder comes back, which calls
 * repeat each week, which agreed times are for meeting, and what the agent has been told to remember. The last card shown for each is
 * its latest state, so a memory that was forgotten, or a weekly call that was stopped, drops out.
 */
function knownFrom(messages: Message[]) {
  const repeats = new Map<string, Repeats | null>();
  const weeklyByCall = new Map<string, boolean>();
  const meetingByMoment = new Map<string, string | null>();
  const memories = new Map<string, MemoryFile>();
  for (const { card } of messages) {
    if (!card) continue;
    if (card.kind === "reminder") repeats.set(card.reminder_id, card.repeats);
    else if (card.kind === "reminders") card.reminders.forEach((line) => repeats.set(line.reminder_id, line.repeats));
    else if (card.kind === "moment") {
      weeklyByCall.set(card.moment_id, card.is_weekly);
      const isMeeting = card.state === "agreed" && card.way === "in_person" && card.chosen_start;
      meetingByMoment.set(card.moment_id, isMeeting ? meetingKey(card.nickname, card.chosen_start!) : null);
    }
    else if (card.kind === "memory" && card.memory) {
      const { memory_id: id, nickname: label, words: text } = card.memory;
      memories.set(id, { id, label, text, canForget: true });
    } else if (card.kind === "memories") {
      for (const { memory_id: id, nickname: label, words: text } of card.memories) {
        memories.set(id, { id, label, text, canForget: true });
      }
    }
  }
  const weekly = new Set([...weeklyByCall].filter(([, isWeekly]) => isWeekly).map(([id]) => id));
  const meetings = new Set(meetingByMoment.values());
  return { repeats, weekly, meetings, memories: [...memories.values()] };
}

/** One person at one moment, however the time was written. */
const meetingKey = (nickname: string, start: string) => `${nickname}|${Date.parse(start)}`;

/** A time `days` from now, on the hour. */
const at = (now: Date, days: number, hour: number): string => {
  const date = new Date(now);
  date.setDate(date.getDate() + days);
  date.setHours(hour, 0, 0, 0);
  return date.toISOString();
};

/** A stretch of free time on a day, `days` from now. */
const free = (now: Date, days: number, from: number, until: number) => ({
  start: at(now, days, from),
  end: at(now, days, until),
});

/**
 * PLACEHOLDER. Invented people and times, so the wall of notes can be seen and used. There is no
 * endpoint for other people's free times yet ("Free now, shared by both sides"). When there is, this
 * function goes, and `loadHome` reads it from there instead.
 */
function placeholderAvailability(now: Date): Availability[] {
  return [
    { id: "riya", person: "Riya", windows: [free(now, 1, 18, 21), free(now, 2, 19, 22)] },
    { id: "dadi", person: "Dadi", windows: [free(now, 1, 17, 19), free(now, 2, 17, 19), free(now, 3, 17, 19)] },
    { id: "nana", person: "Nana", windows: [free(now, 2, 10, 12), free(now, 4, 16, 18)] },
    { id: "meera", person: "Meera", windows: [free(now, 1, 20, 22)] },
    { id: "kabir", person: "Kabir", windows: [free(now, 3, 15, 17), free(now, 4, 19, 21)] },
  ];
}

/** PLACEHOLDER. A few things that might have come in, so the updates panel is never bare. */
function placeholderUpdates(): Update[] {
  return [
    { id: "sample-nudge", kind: "nudge", person: "Dadi", reason: "You haven't spoken to Dadi in a while" },
    { id: "sample-request", kind: "request", person: "Kabir", minutes: 30 },
    { id: "sample-voice", kind: "thought", what: "voice", person: "Nana" },
  ];
}

function placeholderNotes(): Note[] {
  return [
    { id: "n1", title: "Dadi likes calls after 5:00 pm", about: "About Dadi" },
    { id: "n2", title: "Kabir is learning the tabla", about: "About Kabir" },
  ];
}

function placeholderRecommendations(): Recommendation[] {
  return [
    { id: "c1", kind: "film", title: "Pather Panchali", byline: "Satyajit Ray", year: 1955, from: "Nana", line: "Nana says to watch it together", tone: "ink" },
    { id: "c2", kind: "book", title: "The Guide", byline: "R. K. Narayan", year: 1958, from: "Dadi", line: "Dadi read it as a girl", tone: "rust" },
    { id: "c3", kind: "film", title: "The Lunchbox", byline: "Ritesh Batra", year: 2013, from: "Meera", line: "Meera cried at the ending", tone: "blue" },
    { id: "c4", kind: "film", title: "3 Idiots", byline: "Rajkumar Hirani", year: 2009, from: "Kabir", line: "Kabir wants a rewatch with you", tone: "red" },
    { id: "c5", kind: "book", title: "The Panchatantra", byline: "Vishnu Sharma", year: 1900, from: "Ajji", line: "Ajji told these at bedtime", tone: "rust" },
    { id: "c6", kind: "book", title: "The God of Small Things", byline: "Arundhati Roy", year: 1997, from: "Riya", line: "Riya is halfway through it", tone: "ink" },
    { id: "c7", kind: "film", title: "Taare Zameen Par", byline: "Aamir Khan", year: 2007, from: "Meera", line: "Meera thinks of you when it plays", tone: "blue" },
    { id: "c8", kind: "book", title: "Wings of Fire", byline: "A. P. J. Abdul Kalam", year: 1999, from: "Nana", line: "Nana gave you his copy", tone: "red" },
  ];
}

function placeholderMemories(): MemoryFile[] {
  return [
    { id: "m1", label: "Dadi", text: "She said the monsoon makes her miss the old house in Pune, and that she wants to hear about your new job before anyone else." },
    { id: "m2", label: "Kabir", text: "Kabir played his first full taal at the school function and would not stop smiling about it. Ask him to play it for you." },
    { id: "m3", label: "Meera", text: "Meera's birthday is tomorrow. Last year she liked the voice note more than the gift." },
    { id: "m4", label: "Nana", text: "Nana wants to watch Pather Panchali with you, and he remembers the exact cinema where he first saw it." },
    { id: "m5", label: "Ajji", text: "Ajji will give you the pickle recipe if you call before the mangoes are gone. She measures in handfuls." },
    { id: "m6", label: "Riya", text: "Riya starts her new job on Monday. She is nervous, and would like to hear that it will be fine." },
    { id: "m7", label: "Ritu", text: "Ritu moved to Pune in March. She does not like calling, but she answers voice notes within the hour." },
    { id: "m8", label: "Anand", text: "Anand reads before he sleeps, so mornings are better. He is on the third book of the series you lent him." },
  ];
}

const MOST_UPDATES = 8;

/** What has come in from other people, newest first. Each call is shown once, as its latest card. */
function updatesFrom(messages: Message[]): Update[] {
  const updates: Update[] = [];
  const seen = new Set<string>();
  for (const message of [...messages].reverse()) {
    const { card } = message;
    if (!card) continue;
    if (card.kind === "moment") {
      if (seen.has(card.moment_id)) continue;
      seen.add(card.moment_id);
      if (card.state === "asking" && !card.is_mine) {
        const isMeeting = card.way === "in_person";
        updates.push({ id: message.id, kind: "request", person: card.nickname, minutes: card.minutes, isMeeting });
      }
    } else if (card.kind === "suggestions") {
      // Suggestions come in place of the usual question, so they are listed as a request to meet.
      if (seen.has(card.set_id)) continue;
      seen.add(card.set_id);
      if (card.state === "sent" && !card.mine) {
        updates.push({ id: message.id, kind: "request", person: card.nickname, minutes: 0, isMeeting: true });
      }
    } else if (card.kind === "thought" && !card.is_mine) {
      updates.push({ id: message.id, kind: "thought", what: card.thought.kind, person: card.nickname });
    } else if (card.kind === "move") {
      const isMeeting = card.way === "in_person";
      updates.push({ id: message.id, kind: "moved", person: card.nickname, start: card.start, isMeeting });
    } else if (card.kind === "cancel") {
      const isMeeting = card.way === "in_person";
      updates.push({ id: message.id, kind: "cancelled", person: card.nickname, start: card.start, isMeeting });
    } else if (card.kind === "dropped") {
      const isMeeting = card.way === "in_person";
      updates.push({ id: message.id, kind: "dropped", person: card.nickname, start: card.start, isMeeting });
    } else if (card.kind === "talked") {
      // Only the newest question about each person, and only while it is unanswered.
      if (!seen.has(`talked-${card.person_id}`) && card.answer === null) {
        const isMeeting = card.way === "in_person";
        updates.push({ id: message.id, kind: "talked", person: card.nickname, isMeeting });
      }
      seen.add(`talked-${card.person_id}`);
    } else if (card.kind === "plan" && card.is_again_this_week) {
      updates.push({ id: message.id, kind: "weekly", person: card.nickname });
    }
  }
  return updates.slice(0, MOST_UPDATES);
}
