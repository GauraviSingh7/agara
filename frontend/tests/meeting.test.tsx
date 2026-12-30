import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, expect, test, vi } from "vitest";
import type { Card, Message, MomentCard, PlaceOut, PlanCard } from "../src/features/chat/api";
import { ChatScreen } from "../src/features/chat/ChatScreen";
import { Home } from "../src/features/home/Home";
import { flush } from "../src/voice/outbox";
import { WordsProvider, wordsFor } from "../src/voice/words";
import { en } from "../src/voice/words/en";
import { hi } from "../src/voice/words/hi";
import { json } from "./media";

const SUNDAY = "2026-12-27T13:30:00Z";
const MONDAY = "2026-12-28T13:30:00Z";
const MAP = "https://www.google.com/maps/search/?api=1&query=Blue+Tokai";
const CAFE: PlaceOut = { kind: "named", words: "Blue Tokai", map_url: MAP };
const meeting = { way: "in_person", place: CAFE } as const;

// What an in-person card may never say. "Make it a call instead" is the one way out to a call.
const CALL_WORDS = /\b(calls?|phone|ring|join|talk(ed)?|google meet)\b|कॉल|फ़ोन|Meet लिंक/i;

const plan = (changes: Partial<PlanCard> = {}): PlanCard => ({
  kind: "plan",
  nickname: "Riya",
  has_app: true,
  minutes: 90,
  options: [SUNDAY, MONDAY],
  words_to_send: null,
  voice_url: null,
  voice_ms: null,
  voice_words: null,
  from_answer: false,
  left_out: null,
  is_apart: false,
  is_only_once: false,
  repeats: null,
  is_again_this_week: false,
  because: [],
  ...meeting,
  ...changes,
});

const moment = (changes: Partial<MomentCard> = {}): MomentCard => ({
  kind: "moment",
  watching: null,
  moment_id: "m1",
  nickname: "Riya",
  is_mine: true,
  has_app: true,
  minutes: 90,
  state: "asking",
  round: 1,
  is_again: false,
  is_weekly: false,
  agent_may_agree: false,
  moved_from: null,
  options: [SUNDAY, MONDAY],
  chosen_start: null,
  join_url: null,
  thought: null,
  thought_id: null,
  ...meeting,
  ...changes,
});

const agent = (card: unknown, id = "a1"): Message => ({
  id,
  author: "agent",
  words: null,
  voice_url: null,
  duration_ms: null,
  card: card as Card,
  created_at: "2026-12-26T10:00:00Z",
});

let messages: Message[];
let posts: { path: string; body: unknown }[];
let home: object;

beforeEach(async () => {
  messages = [];
  posts = [];
  home = { people: [], next_call: null, reminders: [] };
  vi.stubGlobal("fetch", async (path: string, init?: RequestInit) => {
    if ((init?.method ?? "GET") !== "GET") {
      posts.push({ path, body: JSON.parse(String(init?.body ?? "null")) });
      return json(agent(null));
    }
    if (path === "/v1/chat/messages") return json(messages);
    if (path === "/v1/home") return json(home);
    if (path === "/v1/calendar") return json({ is_available: false });
    return json([]);
  });
  await flush("/v1/chat/messages");
  posts = [];
});

async function show(card: unknown, language = "en") {
  messages = [agent(card)];
  const view = render(
    <MemoryRouter>
      <WordsProvider value={wordsFor(language)}>
        <ChatScreen />
      </WordsProvider>
    </MemoryRouter>,
  );
  await waitFor(() => expect(view.container.querySelector(".card")).toBeTruthy());
  return view.container.querySelector<HTMLElement>(".card")!;
}

/** The card's words, without the switch back to a call. */
function said(card: HTMLElement, asCall: string): string {
  return (card.textContent ?? "").replace(asCall, "");
}

const button = (name: string | RegExp) => screen.getByRole("button", { name });

test("the plan asks to meet, says where, and sends nothing by itself", async () => {
  const card = await show(plan());
  expect(screen.getByText("Ask Riya to meet?")).toBeTruthy();
  expect(screen.getByText("At Blue Tokai")).toBeTruthy();
  expect(screen.getByText("I can't check if it's open, or book a table.")).toBeTruthy();
  expect(screen.queryByText(/Anyone with the link/)).toBeNull();
  const map = screen.getByRole("link", { name: "Open in Maps: Blue Tokai" });
  expect([map.getAttribute("href"), map.getAttribute("target"), map.getAttribute("rel")]).toEqual([
    MAP,
    "_blank",
    "noreferrer",
  ]);
  expect(said(card, en.chat.meet.asCall)).not.toMatch(CALL_WORDS);
  expect(posts).toEqual([]);

  // An untouched place is left out, which means "as shown".
  fireEvent.click(button("Yes, ask Riya"));
  await waitFor(() => expect(posts.map((post) => post.body)).toEqual([{ words: en.chat.meet.line }]));
});

test.each([
  ["a new place", "  Third Wave ", "Third Wave"],
  ["an emptied field, which leaves it open", "", ""],
])("the yes carries %s", async (_, typed, sent) => {
  await show(plan());
  fireEvent.click(button("Change the place"));
  const field = screen.getByRole("textbox", { name: "Where will you meet?" });
  expect(field).toHaveProperty("maxLength", 60);
  fireEvent.change(field, { target: { value: typed } });
  expect(screen.queryByText("At Blue Tokai")).toBeNull();
  fireEvent.click(button("Yes, ask Riya"));
  await waitFor(() => expect(posts[0]?.body).toEqual({ words: en.chat.meet.line, place: sent }));
});

test("a change to the place can be taken back", async () => {
  await show(plan({ place: { kind: "my_home", words: null, map_url: null } }));
  expect(screen.queryByText(/check if it's open/)).toBeNull();
  fireEvent.click(button("Change the place"));
  fireEvent.change(screen.getByRole("textbox", { name: "Where will you meet?" }), {
    target: { value: "Cafe" },
  });
  fireEvent.click(button("Keep it as it was"));
  expect(screen.getByText("At your home")).toBeTruthy();
  fireEvent.click(button("Yes, ask Riya"));
  await waitFor(() => expect(posts[0]?.body).toEqual({ words: en.chat.meet.line }));
});

test("the plan can be made a call instead", async () => {
  await show(plan({ place: { kind: "open", words: null, map_url: null } }));
  expect(screen.getByText("Place not decided yet")).toBeTruthy();
  expect(button("Type a place")).toBeTruthy();
  fireEvent.click(button("Make it a call instead"));
  await waitFor(() => expect(posts[0]?.body).toEqual({ words: null, as_call: true }));
});

test("someone without the app: the plan says the link shows the place", async () => {
  await show(plan({ has_app: false, is_only_once: true, is_apart: true, from_answer: true }));
  expect(screen.getByText(/Anyone with the link can see the place/)).toBeTruthy();
  expect(screen.getByText(en.chat.meet.onlyNext)).toBeTruthy();
  expect(screen.getByText(en.chat.meet.oneEach)).toBeTruthy();
});

test("a typed place is only ever text", async () => {
  const words = '<img src=x onerror="alert(1)">';
  const card = await show(moment({ place: { kind: "named", words, map_url: null } }));
  expect(screen.getByText(`At ${words}`)).toBeTruthy();
  expect(card.querySelector("img")).toBeNull();
});

test("the other person is asked to meet, and no agent can say yes for them", async () => {
  const card = await show(moment({ nickname: "Om", is_mine: false, place: { kind: "their_home", words: null, map_url: null } }));
  expect(screen.getByText("Om wants to meet you")).toBeTruthy();
  expect(screen.getByText("At Om's home")).toBeTruthy();
  expect(screen.getByText(/Tell Om, can we go to Third Wave\?/)).toBeTruthy();
  expect(screen.queryByRole("button", { name: "Let my agent agree" })).toBeNull();
  expect(screen.queryByRole("link")).toBeNull();
  expect(card.textContent).not.toMatch(CALL_WORDS);
});

const CARDS: [string, object, RegExp][] = [
  ["asked", moment(), /has your question/],
  ["agreed", moment({ state: "agreed", chosen_start: SUNDAY }), /You and Riya will meet/],
  ["agreed, with a stray link", moment({ state: "agreed", chosen_start: SUNDAY, join_url: "https://meet.google.com/x" }), /will meet/],
  ["cancelled", moment({ state: "cancelled", moved_from: SUNDAY }), /meeting with Riya is cancelled/],
  ["out of times", moment({ state: "out_of_times", moved_from: SUNDAY }), /The meeting on .* is off/],
  ["turned down", moment({ state: "none_suited" }), /can't meet this time/],
  ["moved", { kind: "move", nickname: "Riya", start: SUNDAY, options: [MONDAY], from_answer: true, minutes: null, ...meeting }, /Move your meeting with Riya\?/],
  ["not movable", { kind: "move", nickname: "Riya", start: SUNDAY, options: [], from_answer: false, minutes: null, ...meeting }, /meeting on .* is still on/],
  ["to cancel", { kind: "cancel", nickname: "Riya", has_app: true, start: SUNDAY, ...meeting }, /Cancel your meeting with Riya\?/],
  ["dropped", { kind: "dropped", nickname: "Riya", has_app: true, start: SUNDAY, ...meeting }, /deleted your meeting with Riya/],
  ["no times", { kind: "no_times", nickname: "Riya", way: "in_person" }, /a time to meet Riya/],
  ["afterwards", { kind: "talked", nickname: "Riya", person_id: "p", language: "en-IN", answer: null, way: "in_person" }, /Did you and Riya meet\?/],
];

test.each(CARDS)("the %s card speaks of meeting, never of a call", async (_, shown, expected) => {
  const card = await show(shown);
  expect(card.textContent).toMatch(expected);
  expect(card.textContent).not.toMatch(CALL_WORDS);
});

test.each(CARDS)("the %s card says nothing of a call in Hindi either", async (_, shown) => {
  const card = await show(shown, "hi");
  expect(card.textContent).not.toMatch(CALL_WORDS);
  expect(card.textContent).not.toContain("undefined");
});

test("not meeting is only noted, with no note to leave", async () => {
  const talked = { kind: "talked", nickname: "Riya", person_id: "p", language: "en-IN", way: "in_person" };
  await show({ ...talked, answer: null });
  expect(button("Yes, we met")).toBeTruthy();
  fireEvent.click(button("Not this time"));
  await waitFor(() => expect(posts[0]?.body).toEqual({ talked: false }));
  cleanup();
  await show({ ...talked, answer: "no" });
  expect(screen.getByText("Okay. Maybe another time.")).toBeTruthy();
  expect(screen.queryByRole("button", { name: /note/ })).toBeNull();
});

test("someone who can only be rung is rung now to agree on meeting", async () => {
  await show({ kind: "call", nickname: "Nana", person_id: "p", nudge_id: null, phone: "+919876543210", best_time: null, left_out: null, ...meeting });
  expect(screen.getByText("Call Nana to agree on when to meet")).toBeTruthy();
  expect(screen.getByText("At Blue Tokai")).toBeTruthy();
  expect(screen.getByRole("link", { name: "Call Nana" })).toBeTruthy();
});

test("a card saved before meetings could be planned still loads", async () => {
  const { way: _way, place: _place, ...old } = plan();
  await show({ ...old, is_in_person: true });
  expect(screen.getByText("Ask Riya for 90 minutes?")).toBeTruthy();
});

test.each([
  ["en", "Meeting with Riya at 7:00 pm", "Meeting on"],
  ["hi", "Riya से मुलाक़ात", "को मुलाक़ात"],
])("home shows a meeting and where, with nothing to join (%s)", async (language, title, onDay) => {
  home = {
    people: [{ id: "p1", nickname: "Riya", next_call: SUNDAY }],
    next_call: { moment_id: "m1", nickname: "Riya", start: SUNDAY, minutes: 90, is_mine: true, join_url: null, ...meeting },
    reminders: [],
  };
  render(
    <MemoryRouter>
      <WordsProvider value={wordsFor(language)}>
        <Home name="Om" agentName="Mitra" />
      </WordsProvider>
    </MemoryRouter>,
  );
  const upNext = (await screen.findByText(new RegExp(title, "i"))).closest("section")!;
  expect(upNext.textContent).toContain("Blue Tokai");
  expect(upNext.textContent).not.toMatch(CALL_WORDS);
  expect(screen.getAllByText(new RegExp(onDay)).length).toBeGreaterThan(0);
});

test("the updates speak of meeting", async () => {
  const move = { kind: "move", nickname: "Riya", start: SUNDAY, options: [], from_answer: false, minutes: null, ...meeting };
  messages = [
    agent(moment({ nickname: "Om", is_mine: false }), "a1"),
    agent(move, "a2"),
    agent({ kind: "talked", nickname: "Dadi", person_id: "p", language: "en-IN", answer: null, way: "in_person" }, "a3"),
  ];
  render(
    <MemoryRouter>
      <Home name="Om" agentName="Mitra" />
    </MemoryRouter>,
  );
  const updates = within((await screen.findByRole("heading", { name: /Updates/ })).closest("section")!);
  expect(await updates.findByText("Om wants to meet you")).toBeTruthy();
  expect(updates.queryByText(/Riya asked to move your meeting on/)).toBeNull();
  expect(updates.queryByText(/Did you and Dadi meet\?/)).toBeNull();
});

test.each([
  ["chat", en.chat.meet, hi.chat.meet],
  ["home", en.home.meet, hi.home.meet],
])("no Hindi text is missing for meeting in the %s", (_, english, hindi) => {
  expect(Object.keys(hindi).sort()).toEqual(Object.keys(english).sort());
  for (const value of Object.values(hindi)) {
    const text = typeof value === "function" ? (value as (...all: unknown[]) => string)("x", 1) : value;
    expect(text).toMatch(/[\u0900-\u097F]/);
  }
});
