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
  is_in_person: false,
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
