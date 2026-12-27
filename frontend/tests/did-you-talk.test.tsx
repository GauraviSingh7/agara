import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, expect, test, vi } from "vitest";
import type { CallCard, Card, Message, TalkedCard } from "../src/features/chat/api";
import { ChatScreen } from "../src/features/chat/ChatScreen";
import { LeaveNote } from "../src/features/calls/LeaveNote";
import { flush } from "../src/voice/outbox";
import { json } from "./media";

const MISSED_CALL = "Nana didn't pick up? Leave a few words.";

const talked = (changes: Partial<TalkedCard> = {}): TalkedCard => ({
  kind: "talked",
  nickname: "Nana",
  person_id: "p-nana",
  language: "hi-IN",
  way: "phone",
  answer: null,
  ...changes,
});

const call = (changes: Partial<CallCard> = {}): CallCard => ({
  kind: "call",
  nickname: "Nana",
  person_id: "p-nana",
  nudge_id: "n1",
  phone: "+919876543210",
  best_time: null,
  left_out: null,
  way: "phone",
  place: null,
  ...changes,
});

const agent = (card: Card, id = "a1"): Message => ({
  id,
  author: "agent",
  words: null,
  voice_url: null,
  duration_ms: null,
  card,
  created_at: "2026-12-26T10:00:00Z",
});

/** The chat's messages, every POST with its body, and empty answers for everything else. */
function serve(messages: Message[]) {
  const server = { messages, posts: [] as { path: string; body: unknown }[] };
  vi.stubGlobal("fetch", async (path: string, init?: RequestInit) => {
    if ((init?.method ?? "GET") === "GET") {
      return json(path === "/v1/chat/messages" ? server.messages : []);
    }
    const body = JSON.parse(String(init?.body ?? "null"));
    server.posts.push({ path, body });
    if (path === "/v1/chat/messages/a1/talked") {
      const answered = agent(talked({ answer: body.talked ? "yes" : "no" }));
      server.messages = [answered];
      return json(answered);
    }
    return json({ call_id: "c1", link: "tel:+919876543210" });
  });
  return server;
}

function openChat() {
  render(
    <MemoryRouter>
      <Routes>
        <Route path="/" element={<ChatScreen />} />
        <Route path="/record" element={<LeaveNote myName="Om" />} />
      </Routes>
    </MemoryRouter>,
  );
}

beforeEach(async () => {
  vi.stubGlobal("fetch", async () => json([]));
  await flush("/v1/chat/messages");
});

test("after a call, the chat asks whether you two talked", async () => {
  serve([agent(talked())]);
  openChat();

  expect(await screen.findByText("Did you and Nana talk?")).toBeTruthy();
  expect(screen.getByRole("button", { name: "Yes, we talked" })).toBeTruthy();
  expect(screen.getByRole("button", { name: "No answer" })).toBeTruthy();
});

test("yes is sent and remembered", async () => {
  const server = serve([agent(talked())]);
  openChat();

  fireEvent.click(await screen.findByRole("button", { name: "Yes, we talked" }));

  expect(await screen.findByText("Good. I'll remember that.")).toBeTruthy();
  expect(server.posts).toEqual([{ path: "/v1/chat/messages/a1/talked", body: { talked: true } }]);
});

test("no answer opens a note for them, ready for a missed call", async () => {
  const server = serve([agent(talked())]);
  openChat();

  fireEvent.click(await screen.findByRole("button", { name: "No answer" }));

  expect(await screen.findByRole("heading", { name: MISSED_CALL })).toBeTruthy();
  expect(server.posts).toEqual([{ path: "/v1/chat/messages/a1/talked", body: { talked: false } }]);
});

test("after no answer, the note can still be left later", async () => {
  serve([agent(talked({ answer: "no" }))]);
  openChat();

  fireEvent.click(await screen.findByRole("button", { name: "Leave Nana a note" }));

  expect(await screen.findByRole("heading", { name: MISSED_CALL })).toBeTruthy();
});

test("tapping Call tells the server who was rung, so it can ask afterwards", async () => {
  const server = serve([agent(call())]);
  openChat();

  fireEvent.click(await screen.findByRole("link", { name: "Call Nana" }));

  await waitFor(() =>
    expect(server.posts).toEqual([
      { path: "/v1/calls", body: { person_id: "p-nana", nudge_id: "n1" } },
    ]),
  );
});

/** The note after "No answer", with the server's answer about when you stop being free. */
function openNote(freeUntil: () => Promise<Response>) {
  vi.stubGlobal("fetch", async (path: string) =>
    path === "/v1/calls/free-until" ? freeUntil() : json([]),
  );
  const state = { person: { id: "p-nana", nickname: "Nana", language: "hi-IN" } };
  render(
    <MemoryRouter initialEntries={[{ pathname: "/record", state }]}>
      <Routes>
        <Route path="/record" element={<LeaveNote myName="Om" />} />
      </Routes>
    </MemoryRouter>,
  );
}

/** A request that is answered when the test says so. */
function later() {
  let answer: (response: Response) => void = () => {};
  const response = new Promise<Response>((resolve) => (answer = resolve));
  return { response, answer };
}

const PLAIN = "I just tried to call you. Call me when you can.";
const TILL_NINE = "I just tried to call you. I'm free till 9 pm. Call me when you can.";
const NINE = "2026-12-27T21:00:00+05:30";

const writeInstead = () => fireEvent.click(screen.getByRole("radio", { name: "Write" }));
const written = () => screen.getByRole<HTMLTextAreaElement>("textbox").value;

test("the time you are free till is put into the words when it arrives", async () => {
  const slow = later();
  openNote(() => slow.response);
  writeInstead();
  expect(written()).toBe(PLAIN);

  slow.answer(json({ free_until: NINE }));
  await waitFor(() => expect(written()).toBe(TILL_NINE));
});

test("words you have changed are left alone", async () => {
  const slow = later();
  openNote(() => slow.response);
  writeInstead();
  fireEvent.change(screen.getByRole("textbox"), { target: { value: "Ring me, Nana" } });

  slow.answer(json({ free_until: NINE }));
  // The suggestion for a voice note shows that the time did arrive.
  fireEvent.click(screen.getByRole("radio", { name: "Voice" }));
  await screen.findByText(TILL_NINE);
});

test.each([
  ["there is none", async () => json({ free_until: null })],
  ["the request fails", async () => Promise.reject(new TypeError("offline"))],
])("the words name no time when %s", async (_, freeUntil) => {
  const asked = vi.fn(freeUntil);
  openNote(asked);
  await waitFor(() => expect(asked).toHaveBeenCalled());
  writeInstead();
  expect(written()).toBe(PLAIN);
});
