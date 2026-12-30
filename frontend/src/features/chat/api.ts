import { request } from "../../voice/http";
import type { ThoughtView } from "../../voice/thought";
import type { LinkedCard } from "../linking/api";
import type { NearbyCard } from "../nearby/api";
import type { SuggestionsCard } from "../suggestions/api";

export const CHAT_PATH = "/v1/chat/messages";

/** A Google Meet, a phone call, or two people in the same place. */
export type Way = "meet" | "phone" | "in_person";

/** Where two people meet, always from the side of whoever is looking. */
export interface PlaceOut {
  /** "my_home" is the home of the person looking, "their_home" of the other one. */
  kind: "named" | "near" | "my_home" | "their_home" | "open";
  /** Only for "named" and "near". A person typed them, so they are only ever shown as text. */
  words: string | null;
  map_url: string | null;
}

/** How they will talk or meet. The place is null unless it is in person. */
interface Meeting {
  way: Way;
  place: PlaceOut | null;
}

export interface WhoCard {
  kind: "who";
  why: "nobody_named" | "none_planned" | "not_in_circle" | "not_heard" | "no_answer" | "daily_limit";
  name_said: string | null;
  people: { person_id: string; nickname: string }[];
}

/** What the agent understood. Nothing is sent before the person says yes. */
export interface PlanCard extends Meeting {
  kind: "plan";
  nickname: string;
  /** The one it reaches them in, and whether that was asked for just this once. */
  language?: string;
  is_language_asked?: boolean;
  /** It reaches their own chat. Otherwise it goes by WhatsApp. */
  has_app: boolean;
  minutes: number | null;
  /** Times to offer. Empty when only a thought is sent. */
  options: string[];
  words_to_send: string | null;
  voice_url: string | null;
  voice_ms: number | null;
  voice_words: string | null;
  /** They named the time themselves, in an answer from their page. */
  from_answer: boolean;
  /** A second person they asked for in the same message, who is not part of this plan. */
  left_out: string | null;
  /** They asked for one call with several people, and get one with each. */
  is_apart: boolean;
  /** They asked for it every week, and this is only the next call. */
  is_only_once: boolean;
  /** Asked for again each week, after a yes. */
  repeats: Repeats | null;
  /** The agent brought this up by itself, for a call that is every week. */
  is_again_this_week: boolean;
  /** What they once said about this person that these times fit. */
  because: string[];
  /** In person, with the place still open, and someone with the app to suggest places to. */
  can_suggest?: boolean;
  /** They have not yet said which area they are usually in, which a search needs. */
  needs_area?: boolean;
  /** A search for places goes on in the background, or ended with nothing. */
  places?: "looking" | "none" | null;
}

export interface CallCard {
  kind: "call";
  nickname: string;
  person_id: string;
  /** Set when the agent suggested this call. */
  nudge_id: string | null;
  phone: string | null;
  best_time: string | null;
  /** Where that time is kept now. Null once it was removed or moved. */
  kept_in?: "reminders" | "calendar" | null;
  left_out: string | null;
  /** "in_person": someone who can only be rung, so they are rung now to agree on meeting. */
  way: "phone" | "in_person";
  place: PlaceOut | null;
}

/** Afterwards: "Did you two talk?", or "Did you two meet?" */
export interface TalkedCard {
  kind: "talked";
  nickname: string;
  person_id: string;
  language: string;
  way: Way;
  answer: "yes" | "no" | null;
}

/** A request to talk, as this person sees it. */
export interface MomentCard extends Meeting {
  kind: "moment";
  moment_id: string;
  nickname: string;
  is_mine: boolean;
  has_app: boolean;
  minutes: number;
  /** The film they watch together during the call. */
  watching: string | null;
  /** out_of_times: nothing left suits both, and the asker can let the agents look further. */
  state: "asking" | "agreed" | "none_suited" | "out_of_times" | "cancelled" | "over";
  /** The agreed time that was given up, when the call was moved or cancelled. */
  moved_from: string | null;
  /** Goes up each time the agents offer new times. */
  round: number;
  /** Other times were turned down before these. */
  is_again: boolean;
  /** The asker's agent asks again each week. */
  is_weekly: boolean;
  /** Your agent may agree with this person by itself. Never true for the asker. */
  agent_may_agree: boolean;
  options: string[];
  chosen_start: string | null;
  join_url: string | null;
  thought: ThoughtView | null;
  thought_id: string | null;
}

/** Other times for a call. The agreed time stands until they say yes. */
export interface MoveCard extends Meeting {
  kind: "move";
  nickname: string;
  /** The agreed time. Null while they are still being asked. */
  start: string | null;
  /** Empty when nothing else suits both. */
  options: string[];
  from_answer: boolean;
  /** How long it would be then, if that is what changes. */
  minutes: number | null;
}

export interface CancelCard extends Meeting {
  kind: "cancel";
  nickname: string;
  has_app: boolean;
  start: string | null;
}

/** They deleted an agreed call in Google Calendar. */
export interface DroppedCard extends Meeting {
  kind: "dropped";
  nickname: string;
  has_app: boolean;
  start: string;
}

export interface ThoughtCard {
  kind: "thought";
  nickname: string;
  is_mine: boolean;
  has_app: boolean;
  thought: ThoughtView;
  /** Null when it is someone else's, so there is nothing for this person to delete. */
  thought_id: string | null;
}

export type Repeats = "daily" | "weekdays" | "weekly" | "monthly" | "yearly";

export interface ReminderLine {
  reminder_id: string;
  next_free?: boolean;
  what: string;
  /** Null when they said no time. */
  at: string | null;
  state: "pending" | "fired" | "done" | "cancelled";
  /** How often it comes back. Null for once. */
  repeats: Repeats | null;
}

export interface ReminderCard extends ReminderLine {
  kind: "reminder";
  /** It is time. Otherwise it was only just kept. */
  is_due: boolean;
  /** They asked for it again and again. */
  is_only_once: boolean;
}

/** Something they told their agent about a person. Only they ever see it. */
export interface MemoryLine {
  memory_id: string;
  nickname: string;
  words: string;
}

export interface MemoryCard {
  kind: "memory";
  /** Null once it is forgotten. */
  memory: MemoryLine | null;
  is_used_for_times: boolean;
  /** A birthday they are reminded of. */
  reminds_at: string | null;
  /** It took the place of something they said before. */
  is_changed: boolean;
}

export interface MemoriesCard {
  kind: "memories";
  /** Null when it is about everyone. */
  nickname: string | null;
  to_forget: boolean;
  memories: MemoryLine[];
}

export interface CalendarCard {
  kind: "calendar";
  state: "found" | "not_connected" | "unavailable";
  start: string;
  end: string;
  events: { title: string; start: string; end: string; all_day: boolean }[];
}

export type HelpWhy =
  | "not_understood"
  | "nobody_yet"
  | "time_passed"
  | "not_heard"
  | "no_answer"
  | "daily_limit"
  | "no_call"
  | "left_alone"
  | "about_whom"
  | "hello"
  | "thanks"
  | "bye"
  | "no_message"
  | "no_calls"
  | "nothing_open"
  | "weekly_stopped"
  | "tap_each";

export type Card =
  | WhoCard
  | PlanCard
  | { kind: "no_times"; nickname: string; way: Way }
  | CallCard
  | MomentCard
  | MoveCard
  | CancelCard
  | DroppedCard
  | TalkedCard
  | ThoughtCard
  | ReminderCard
  | { kind: "reminders"; reminders: ReminderLine[] }
  | MemoryCard
  | MemoriesCard
  | CalendarCard
  | SuggestionsCard
  | NearbyCard
  | LinkedCard
  | { kind: "help"; why: HelpWhy };

export interface Message {
  id: string;
  author: "me" | "agent";
  words: string | null;
  voice_url: string | null;
  duration_ms: number | null;
  /** Null when what it was about is gone. */
  card: Card | null;
  created_at: string;
}

const send = <T>(path: string, method: "POST" | "PUT", body: unknown) =>
  request<T>(path, {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });

export const listMessages = () => request<Message[]>(CHAT_PATH);

/** One thing they told their agent, and who it is about. The whole list, not what the chat still shows. */
export interface MemoryRow {
  memory_id: string;
  person_id: string;
  nickname: string;
  /** `written` is a note you wrote yourself, in Notes. The others are what your agent keeps. */
  kind: "good_time" | "bad_time" | "note" | "written";
  words: string;
  created_at: string;
}

export const listMemories = () => request<MemoryRow[]>("/v1/memories");

/** A note you write yourself about someone in your circle. It is kept like what you tell your agent. */
export const writeNote = (personId: string, words: string) =>
  request<MemoryRow>("/v1/memories", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ person_id: personId, words }),
  });

export const listNewer = (than: string) =>
  request<Message[]>(`${CHAT_PATH}?since=${encodeURIComponent(than)}`);

export const getMessage = (id: string) => request<Message>(`${CHAT_PATH}/${id}`);

export const choosePerson = (id: string, personId: string) =>
  send<Message>(`${CHAT_PATH}/${id}/person`, "POST", { person_id: personId });

/** What a plan for meeting can change with its yes. */
export interface YesChanges {
  /** The place as they typed it. "" leaves it open, and absent means as shown. */
  place?: string;
  /** Plan it again as a call. Nothing is sent by this. */
  as_call?: boolean;
}

/** Without words, the voice note from the chat is sent. */
export const sayYes = (id: string, words: string | null, changes?: YesChanges) =>
  send<Message>(`${CHAT_PATH}/${id}/yes`, "POST", { words, ...changes });

export const answerTalked = (id: string, talked: boolean) =>
  send<Message>(`${CHAT_PATH}/${id}/talked`, "POST", { talked });

export const settleDropped = (id: string, choice: "move" | "cancel" | "keep") =>
  send<Message>(`${CHAT_PATH}/${id}/dropped`, "POST", { choice });

/** With null, none of the times suit, and the two agents look for others. */
export const answerMoment = (momentId: string, start: string | null, round: number) =>
  send<void>(`/v1/moments/${momentId}/answer`, "POST", { start, round });

export const declineMoment = (momentId: string) =>
  request<void>(`/v1/moments/${momentId}/decline`, { method: "POST" });

/** Lets the agents look past the days you first gave. */
export const lookLater = (momentId: string) =>
  request<void>(`/v1/moments/${momentId}/later`, { method: "POST" });

/** Lets your agent agree with this person by itself, or takes that back. */
export const letAgentAgree = (momentId: string, isAllowed: boolean) =>
  request<void>(`/v1/moments/${momentId}/allow`, { method: isAllowed ? "PUT" : "DELETE" });

export const addMeetLink = (momentId: string, url: string) =>
  send<void>(`/v1/moments/${momentId}/meet-link`, "PUT", { url });

/** Don't ask again next week. This week's call stays. */
export const stopWeekly = (momentId: string) =>
  request<void>(`/v1/moments/${momentId}/weekly`, { method: "DELETE" });

/** They asked the agent to forget something it keeps about a person. */
export const forgetMemory = (memoryId: string) =>
  request<void>(`/v1/memories/${memoryId}`, { method: "DELETE" });
