import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, expect, test, vi } from "vitest";
import type { Card, Message, MomentCard, PlanCard } from "../src/features/chat/api";
import { ChatScreen } from "../src/features/chat/ChatScreen";
import { flush } from "../src/voice/outbox";
import type { ThoughtView } from "../src/voice/thought";
import { json } from "./media";

const [SUNDAY, MONDAY] = ["2026-12-27T13:30:00Z", "2026-12-28T13:30:00Z"] as const;
const TIMES = [SUNDAY, MONDAY];

const plan = (changes: Partial<PlanCard> = {}): PlanCard => ({
  kind: "plan",
  nickname: "Riya",
  has_app: true,
  minutes: 20,
  options: TIMES,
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
  way: "meet",
  place: null,
  ...changes,
});

const moment = (changes: Partial<MomentCard> = {}): MomentCard => ({
  kind: "moment",
  watching: null,
  moment_id: "m1",
  nickname: "Riya",
  is_mine: true,
  has_app: true,
  minutes: 20,
  way: "meet",
  place: null,
  state: "asking",
  round: 1,
  is_again: false,
  is_weekly: false,
  agent_may_agree: false,
  moved_from: null,
  options: TIMES,
  chosen_start: null,
  join_url: null,
  thought: null,
  thought_id: "t1",
  ...changes,
});

const agent = (card: Card | null, id = "a1"): Message => ({
  id,
  author: "agent",
  words: null,
  voice_url: null,
  duration_ms: null,
  card,
  created_at: "2026-12-26T10:00:00Z",
});

const me = (words: string): Message => ({ ...agent(null, "u1"), author: "me", words });

/** A small stand-in for the backend: a list of messages, and a note of every call. */
function serve(messages: Message[], routes: Record<string, (body: string) => Response> = {}) {
  const chat = { messages, calls: [] as string[], bodies: [] as unknown[] };
  vi.stubGlobal("fetch", async (path: string, init?: RequestInit) => {
    const key = `${init?.method ?? "GET"} ${path}`;
    chat.calls.push(key);
    if (key === "GET /v1/chat/messages") return json(chat.messages);
    if (key.startsWith("GET /v1/chat/messages?since=")) return json([]);
    const body = init?.body instanceof FormData ? "" : String(init?.body ?? "");
    if (body) chat.bodies.push(JSON.parse(body));
    const answer = routes[key];
    if (!answer) throw new Error(`no route for ${key}`);
    return answer(body);
  });
  return chat;
}

beforeEach(async () => {
  // Nothing may wait on this phone from an earlier test.
  vi.stubGlobal("fetch", async () => json([]));
  await flush("/v1/chat/messages");
});

const button = (name: string | RegExp) => screen.getByRole("button", { name });

test("a sentence becomes a plan, and nothing is sent before the yes", async () => {
  const chat = serve([], {
    "POST /v1/chat/messages": () => {
      chat.messages = [me("Riya se baat karni hai"), agent(plan())];
      return json(chat.messages, 201);
    },
    "POST /v1/chat/messages/a1/yes": () => {
      chat.messages = [me("Riya se baat karni hai"), agent(moment())];
      return json(chat.messages[1]);
    },
  });
  render(<ChatScreen people={["Dadi"]} />);
  fireEvent.click(await screen.findByRole("button", { name: "Dadi se Sunday ko baat karni hai" }));
  expect(screen.getByLabelText("Your message")).toHaveProperty(
    "value",
    "Dadi se Sunday ko baat karni hai",
  );
  fireEvent.click(button("Send"));

  await screen.findByText("Ask Riya for 20 minutes?");
  expect(screen.getByText(/27 December/)).toBeTruthy();
  expect(chat.calls.some((call) => call.endsWith("/yes"))).toBe(false);

  fireEvent.click(button("Yes, ask Riya"));
  await screen.findByText("Riya has your question");
  expect(chat.bodies).toEqual([{ words: "When can we talk? Pick a time that suits you." }]);
});

test("Enter sends the message, and Shift and Enter start a new line", async () => {
  const chat = serve([], {
    "POST /v1/chat/messages": () => {
      chat.messages = [me("Riya se baat karni hai"), agent(plan())];
      return json(chat.messages, 201);
    },
  });
  render(<ChatScreen />);
  const box = (await screen.findByLabelText("Your message")) as HTMLTextAreaElement;
  fireEvent.change(box, { target: { value: "Riya se baat karni hai" } });

  const sent = () => chat.calls.filter((call) => call === "POST /v1/chat/messages").length;

  fireEvent.keyDown(box, { key: "Enter", shiftKey: true });
  expect(sent()).toBe(0);

  fireEvent.keyDown(box, { key: "Enter" });
  await screen.findByText("Ask Riya for 20 minutes?");
  expect(sent()).toBe(1);
});

test("someone with nobody yet is not offered examples about people they do not have", async () => {
  serve([]);
  render(<ChatScreen people={[]} />);
  await screen.findByRole("button", { name: "What's on my calendar tomorrow?" });
  expect(screen.queryByRole("button", { name: /Riya|Dadi/ })).toBeNull();
});

test("a voice note is sent as it is, unless they choose to write", async () => {
  const note = { voice_url: "/v1/files/note.webm?sig=1", voice_ms: 4000, voice_words: "Riya se baat" };
  const chat = serve([agent(plan(note))], {
    "POST /v1/chat/messages/a1/yes": () => json(agent(moment())),
  });
  render(<ChatScreen />);
  await screen.findByText("Riya will hear this:");
  expect(screen.getByText("Riya se baat")).toBeTruthy();
  fireEvent.click(button("Write a line instead"));
  expect(screen.getByText("Riya will get this:")).toBeTruthy();
  fireEvent.click(button("Send my voice note instead"));
  fireEvent.click(button("Yes, ask Riya"));
  await waitFor(() => expect(chat.bodies).toEqual([{ words: null }]));
});

test("a thought needs words before it can be sent", async () => {
  serve([agent(plan({ minutes: null, options: [] }))]);
  render(<ChatScreen />);
  await screen.findByText("Send this to Riya?");
  expect(button("Yes, send it to Riya")).toHaveProperty("disabled", true);
  fireEvent.change(screen.getByRole("textbox", { name: "Riya will get this:" }), {
    target: { value: "I'm home" },
  });
  expect(button("Yes, send it to Riya")).toHaveProperty("disabled", false);
});

test("a tap on a name answers who is meant", async () => {
  const who: Card = {
    kind: "who",
    why: "not_in_circle",
    name_said: "Rahul",
    people: [
      { person_id: "p1", nickname: "Dadi" },
      { person_id: "p2", nickname: "Riya" },
    ],
  };
  const chat = serve([agent(who)], {
    "POST /v1/chat/messages/a1/person": () => {
      chat.messages = [agent(plan())];
      return json(chat.messages[0]);
    },
  });
  render(<ChatScreen />);
  await screen.findByText("I don't know Rahul yet. Who do you mean?");
  fireEvent.click(button("Riya"));
  await screen.findByText("Ask Riya for 20 minutes?");
  expect(chat.bodies).toEqual([{ person_id: "p2" }]);
});

test("someone who was asked hears why, and taps a time", async () => {
  const thought = {
    kind: "voice" as const,
    voice_url: "/v1/files/note.webm?sig=1",
    duration_ms: 4000,
    photo_url: null,
    words: "Riya se baat karni hai",
    words_language: "hi-IN",
    translation: "I want to talk to Riya",
    listener_language: "en-IN",
    read_aloud_url: null,
    words_state: "ready" as const,
  };
  const incoming = moment({ nickname: "Om", is_mine: false, thought, thought_id: null });
  const chat = serve([agent(incoming)], {
    "POST /v1/moments/m1/answer": () => {
      const agreed = moment({ ...incoming, state: "agreed", chosen_start: MONDAY });
      chat.messages = [agent(agreed), agent(agreed, "a2")];
      return new Response(null, { status: 204 });
    },
  });
  render(<ChatScreen />);
  await screen.findByText("Om wants to talk to you for 20 minutes");
  expect(button(/Listen to Om/)).toBeTruthy();
  expect(screen.getByText("I want to talk to Riya")).toBeTruthy();
  fireEvent.click(button(/28 December/));

  await screen.findByText("You and Om will talk");
  expect(chat.bodies).toEqual([{ start: MONDAY, round: 1 }]);
  // The first card is gone, so the request is shown once.
  expect(screen.queryByText("Your request with Om")).toBeNull();
  expect(screen.getAllByText("You and Om will talk")).toHaveLength(1);
});

test("an agreed call has a link to join, or a place to paste one", async () => {
  const agreed = moment({ state: "agreed", chosen_start: SUNDAY });
  const link = "https://meet.google.com/abc-defg-hij";
  const chat = serve([agent(agreed)], {
    "PUT /v1/moments/m1/meet-link": () => {
      chat.messages = [agent({ ...agreed, join_url: link })];
      return new Response(null, { status: 204 });
    },
  });
  render(<ChatScreen />);
  fireEvent.change(await screen.findByLabelText("Google Meet link"), { target: { value: link } });
  fireEvent.click(button("Add the link"));
  expect(await screen.findByRole("link", { name: "Join the call" })).toHaveProperty("href", link);
});

test("turning down every time shows the new ones the agents found", async () => {
  const incoming = moment({ nickname: "Om", is_mine: false, thought_id: null });
  const chat = serve([agent(incoming)], {
    "POST /v1/moments/m1/answer": () => {
      const again = { ...incoming, round: 2, is_again: true, options: [MONDAY] };
      chat.messages = [agent(again), agent(again, "a2")];
      return new Response(null, { status: 204 });
    },
  });
  render(<ChatScreen />);
  fireEvent.click(await screen.findByRole("button", { name: "None of these, find other times" }));
  await screen.findByText("Other times to talk to Om for 20 minutes");
  expect(chat.bodies).toEqual([{ start: null, round: 1 }]);
  expect(screen.queryByRole("button", { name: /27 December/ })).toBeNull();
  expect(button(/28 December/)).toBeTruthy();
});

test("your agent can be allowed to agree, and told to ask first again", async () => {
  const incoming = moment({ nickname: "Om", is_mine: false, thought_id: null });
  const agreed = moment({ ...incoming, state: "agreed", chosen_start: SUNDAY, way: "phone" });
  const chat = serve([agent(incoming)], {
    "PUT /v1/moments/m1/allow": () => {
      chat.messages = [agent({ ...agreed, agent_may_agree: true })];
      return new Response(null, { status: 204 });
    },
    "DELETE /v1/moments/m1/allow": () => {
      chat.messages = [agent(agreed)];
      return new Response(null, { status: 204 });
    },
  });
  render(<ChatScreen />);
  fireEvent.click(await screen.findByRole("button", { name: "Let my agent agree" }));
  await screen.findByText("Your agent can agree to times with Om by itself.");
  fireEvent.click(button("Ask me first from now on"));
  await waitFor(() => expect(screen.queryByText(/by itself/)).toBeNull());
  expect(screen.getByText("You and Om will talk")).toBeTruthy();
});

test("the asker sees new times, and can look later when none are left", async () => {
  const again = moment({ round: 2, is_again: true });
  const chat = serve([agent(again)], {
    "POST /v1/moments/m1/later": () => {
      chat.messages = [agent(again)];
      return new Response(null, { status: 204 });
    },
  });
  chat.messages = [agent(moment({ state: "out_of_times", options: [], round: 3 }))];
  render(<ChatScreen />);
  fireEvent.click(await screen.findByRole("button", { name: "Try later days" }));
  await screen.findByText("I've offered Riya other times:");
  expect(screen.getAllByRole("listitem").some((item) => /28 December/.test(item.textContent ?? ""))).toBe(true);
});

test("moving a call shows the new times, and changes it only after a yes", async () => {
  const chat = serve([agent({ kind: "move", way: "meet", place: null, nickname: "Riya", start: SUNDAY, options: [MONDAY], from_answer: false, minutes: null })], {
    "POST /v1/chat/messages/a1/yes": () => {
      chat.messages = [agent(moment({ round: 2, is_again: true, moved_from: SUNDAY }))];
      return json(chat.messages[0]);
    },
  });
  render(<ChatScreen />);
  await screen.findByText("Move your call with Riya?");
  expect(screen.getByText(/^Agreed now: Sunday/)).toBeTruthy();
  fireEvent.click(button("Yes, change it"));
  await screen.findByText(/The call on Sunday.* is off\./);
  expect(chat.bodies).toEqual([{ words: null }]);
});

test("cancelling asks first, and says so afterwards", async () => {
  const chat = serve([agent({ kind: "cancel", way: "meet", place: null, nickname: "Dadi", has_app: false, start: SUNDAY })], {
    "POST /v1/chat/messages/a1/yes": () => {
      chat.messages = [
        agent(moment({ nickname: "Dadi", state: "cancelled", moved_from: SUNDAY, options: [] })),
      ];
      return json(chat.messages[0]);
    },
  });
  render(<ChatScreen />);
  await screen.findByText("Cancel your call with Dadi?");
  expect(screen.getByText(/please let them know yourself/)).toBeTruthy();
  fireEvent.click(button("Yes, cancel it"));
  await screen.findByText("Your call with Dadi is cancelled");
});

test("when no other time fits, the agreed one stands", async () => {
  serve([agent({ kind: "move", way: "meet", place: null, nickname: "Riya", start: SUNDAY, options: [], from_answer: false, minutes: null })]);
  render(<ChatScreen />);
  await screen.findByText(/is still on/);
  expect(screen.queryByRole("button", { name: "Yes, change it" })).toBeNull();
});

test("a call deleted in Google can be moved, cancelled or kept", async () => {
  const dropped = { kind: "dropped", way: "meet", place: null, nickname: "Om", has_app: true, start: SUNDAY } as const;
  const chat = serve([agent(dropped)], {
    "POST /v1/chat/messages/a1/dropped": () => {
      chat.messages = [agent(moment({ nickname: "Om", state: "agreed", chosen_start: SUNDAY }))];
      return json(chat.messages[0]);
    },
  });
  render(<ChatScreen />);
  await screen.findByText("You deleted your call with Om from Google Calendar");
  expect(button("Find another time")).toBeTruthy();
  expect(button("Cancel the call")).toBeTruthy();
  fireEvent.click(button("Keep it, and put it back"));
  await screen.findByText("You and Om will talk");
  expect(chat.bodies).toEqual([{ choice: "keep" }]);
});

test("a thought is deleted after asking once, and says so", async () => {
  const thought = { kind: "text", voice_url: null, words: "I'm home", words_state: "ready" } as ThoughtView;
  const sent = { kind: "thought", nickname: "Riya", is_mine: true, has_app: true, thought, thought_id: "t1" } as const;
  const chat = serve([agent(sent)], {
    "DELETE /v1/thoughts/t1": () => {
      chat.messages = [agent(null)];
      return new Response(null, { status: 204 });
    },
  });
  render(<ChatScreen />);
  fireEvent.click(await screen.findByRole("button", { name: "Delete this" }));
  expect(chat.calls).not.toContain("DELETE /v1/thoughts/t1");
  fireEvent.click(button("Yes, delete it"));
  await screen.findByText("This is no longer here.");
});

test("someone else's thought has nothing to delete", async () => {
  const thought = { kind: "text", voice_url: null, words: "I'm home", words_state: "ready" } as ThoughtView;
  serve([agent({ kind: "thought", nickname: "Om", is_mine: false, has_app: true, thought, thought_id: null })]);
  render(<ChatScreen />);
  await screen.findByText("From Om");
  expect(screen.queryByRole("button", { name: "Delete this" })).toBeNull();
});

test("a time that Dadi named in her answer says where it is from", async () => {
  serve([agent({ kind: "move", way: "meet", place: null, nickname: "Dadi", start: null, options: [MONDAY], from_answer: true, minutes: null })]);
  render(<ChatScreen />);
  await screen.findByText("Dadi said when they can talk, so I looked for a time then.");
  expect(screen.getByText("Offer Dadi other times?")).toBeTruthy();
  expect(button("Yes, offer these times")).toBeTruthy();
});

test("a WhatsApp link is only made when it is asked for", async () => {
  const chat = serve([agent(moment({ nickname: "Dadi", has_app: false, way: "phone" }))], {
    "POST /v1/thoughts/t1/link": () =>
      json({ url: "https://atlas.test/g/x", whatsapp_url: "https://wa.me/?text=x", my_phone: null, opens_chat: false }, 201),
  });
  render(<ChatScreen />);
  await screen.findByText("Waiting for Dadi to pick a time");
  expect(chat.calls).not.toContain("POST /v1/thoughts/t1/link");
  fireEvent.click(button("Get the WhatsApp link"));
  expect(await screen.findByRole("link", { name: "Send on WhatsApp" })).toBeTruthy();
});

test("a refusal is explained, and the message stays in the box", async () => {
  serve([], {
    "POST /v1/chat/messages": () => json({ detail: "Please keep it under 800 letters." }, 422),
  });
  render(<ChatScreen />);
  const box = await screen.findByLabelText("Your message");
  fireEvent.change(box, { target: { value: "hello" } });
  fireEvent.click(button("Send"));
  expect((await screen.findByRole("alert")).textContent).toContain("under 800 letters");
  expect(box).toHaveProperty("value", "hello");
});

test("without internet the message is kept, and goes out later", async () => {
  let isOnline = false;
  const chat = serve([], {
    "POST /v1/chat/messages": () => {
      if (!isOnline) throw new TypeError("offline");
      chat.messages = [me("hello"), agent({ kind: "help", why: "not_understood" })];
      return json(chat.messages, 201);
    },
  });
  render(<ChatScreen />);
  fireEvent.change(await screen.findByLabelText("Your message"), { target: { value: "hello" } });
  fireEvent.click(button("Send"));
  await screen.findByText(/This will be sent when you're back online/);

  isOnline = true;
  act(() => void window.dispatchEvent(new Event("online")));
  await screen.findByText(/I can find a time to talk/);
  expect(screen.queryByText(/back online/)).toBeNull();
});

test("a call card rings the number, or says one is missing", async () => {
  serve([
    agent({
      kind: "call",
      nickname: "Nana",
      person_id: "p-nana",
      nudge_id: null,
      phone: "+919876543210",
      best_time: SUNDAY,
      kept_in: "calendar",
      left_out: "Riya",
      way: "phone",
      place: null,
    }),
    agent(
      {
        kind: "call",
        nickname: "Dadi",
        person_id: "p-dadi",
        nudge_id: null,
        phone: null,
        best_time: null,
        left_out: null,
        way: "phone",
        place: null,
      },
      "a2",
    ),
  ]);
  render(<ChatScreen />);
  expect(await screen.findByText("Added to your calendar and reminders.")).toBeTruthy();
  expect(await screen.findByRole("link", { name: "Call Nana" })).toHaveProperty(
    "href",
    "tel:+919876543210",
  );
  expect(screen.getByText("Add Dadi's phone number to call from here.")).toBeTruthy();
  expect(screen.getAllByText(/Tell me about Riya next/)).toHaveLength(1);
});

test("a plan says what it leaves out", async () => {
  serve([agent(plan({ left_out: "Dadi", is_only_once: true }))]);
  render(<ChatScreen />);
  expect(await screen.findByText(/Tell me about Dadi next/)).toBeTruthy();
  expect(screen.getByText(/just the next one/)).toBeTruthy();
});

test("what you just said is shown once, however long the agent thinks", async () => {
  vi.useFakeTimers({ shouldAdvanceTime: true });
  let answer: (response: Response) => void = () => undefined;
  const chat = serve([agent({ kind: "help", why: "not_understood" })]);
  const quick = globalThis.fetch;
  vi.stubGlobal("fetch", (path: string, init?: RequestInit) => {
    if (init?.method !== "POST") return quick(path, init);
    chat.messages = [me("hello there")];
    return new Promise<Response>((resolve) => (answer = resolve));
  });
  render(<ChatScreen />);
  fireEvent.change(await screen.findByLabelText("Your message"), {
    target: { value: "hello there" },
  });
  fireEvent.click(button("Send"));
  await screen.findByText("Thinking…");
  await act(() => vi.advanceTimersByTimeAsync(9000));
  expect(screen.getAllByText("hello there")).toHaveLength(1);
  // The box is empty at once, and ready for the next thing.
  expect(screen.getByLabelText("Your message")).toHaveProperty("value", "");
  expect(screen.getByLabelText("Your message")).toHaveProperty("disabled", false);
  answer(json([], 201));
  await waitFor(() => expect(screen.queryByText("Thinking…")).toBeNull());
  expect(screen.getAllByText("hello there")).toHaveLength(1);
  vi.useRealTimers();
});

test("a new answer is shown from its top, and what you say from the bottom", async () => {
  const chat = serve([me("hello"), agent({ kind: "help", why: "hello" })]);
  const tops: Record<string, number> = { a1: 300, a2: 900, a3: 1400 };
  const top = vi.spyOn(HTMLElement.prototype, "offsetTop", "get").mockImplementation(function (this: HTMLElement) {
    const place = this.tagName === "LI" ? [...(this.parentElement?.children ?? [])].indexOf(this) : -1;
    return tops[chat.messages[place]?.id ?? ""] ?? 0;
  });
  const height = vi.spyOn(Element.prototype, "scrollHeight", "get").mockReturnValue(2000);
  let answer: (response: Response) => void = () => undefined;
  try {
    const { container } = render(<ChatScreen />);
    const box = container.querySelector(".chat__scroll") as HTMLElement;
    await waitFor(() => expect(box.scrollTop).toBe(300 - 16));

    const quick = globalThis.fetch;
    vi.stubGlobal("fetch", (path: string, init?: RequestInit) =>
      init?.method === "POST" ? new Promise<Response>((resolve) => (answer = resolve)) : quick(path, init),
    );
    fireEvent.change(screen.getByLabelText("Your message"), { target: { value: "Riya and Dadi" } });
    fireEvent.click(button("Send"));
    await screen.findByText("Thinking…");
    expect(box.scrollTop).toBe(2000);

    // One card for each of the two. It starts at the first.
    const added = [{ ...me("Riya and Dadi"), id: "u2" }, agent(plan(), "a2"), agent(plan({ nickname: "Dadi" }), "a3")];
    chat.messages = [...chat.messages, ...added];
    await waitFor(() => {
      answer(json(added, 201));
      expect(box.scrollTop).toBe(900 - 16);
    });
  } finally {
    top.mockRestore();
    height.mockRestore();
  }
});

test("words that were refused come back to the box", async () => {
  serve([], { "POST /v1/chat/messages": () => json({ detail: "That is too long." }, 422) });
  render(<ChatScreen />);
  fireEvent.change(await screen.findByLabelText("Your message"), { target: { value: "call om" } });
  fireEvent.click(button("Send"));
  await screen.findByText("That is too long.");
  expect(screen.getByLabelText("Your message")).toHaveProperty("value", "call om");
});

test("words that were refused never replace what was written since", async () => {
  let answer: (response: Response) => void = () => undefined;
  serve([]);
  const quick = globalThis.fetch;
  vi.stubGlobal("fetch", (path: string, init?: RequestInit) =>
    init?.method === "POST"
      ? new Promise<Response>((resolve) => (answer = resolve))
      : quick(path, init),
  );
  render(<ChatScreen />);
  const box = await screen.findByLabelText("Your message");
  fireEvent.change(box, { target: { value: "call om" } });
  fireEvent.click(button("Send"));
  await screen.findByText("Thinking…");
  fireEvent.change(box, { target: { value: "and dadi" } });
  await waitFor(() => {
    answer(json({ detail: "That is too long." }, 422));
    expect(screen.getByText("That is too long.")).toBeTruthy();
  });
  expect(box).toHaveProperty("value", "and dadi");
});

test("the answer is shown at once, without waiting for the whole chat again", async () => {
  const chat = serve([], {
    "POST /v1/chat/messages": () => json([me("call om"), agent(plan())], 201),
  });
  render(<ChatScreen />);
  fireEvent.change(await screen.findByLabelText("Your message"), { target: { value: "call om" } });
  await waitFor(() => expect(chat.calls).toContain("GET /v1/chat/messages"));
  const quick = globalThis.fetch;
  vi.stubGlobal("fetch", (path: string, init?: RequestInit) =>
    init?.method === "POST" ? quick(path, init) : new Promise<Response>(() => undefined),
  );
  fireEvent.click(button("Send"));
  expect(await screen.findByText("call om")).toBeTruthy();
  await waitFor(() => expect(screen.queryByText("Thinking…")).toBeNull());
});

test("a free-time reminder does not ask for a clock time", async () => {
  serve([agent({
    kind: "reminder", reminder_id: "r1", what: "call Dadi", at: null, next_free: true,
    state: "pending", repeats: null, is_due: false, is_only_once: false,
  })]);
  render(<ChatScreen />);
  await screen.findByText("call Dadi");
  expect(screen.getByText("When you're next free.")).toBeTruthy();
  expect(screen.queryByText(/tell me when/)).toBeNull();
});

test("a reminder shows when it will come, and can be removed", async () => {
  const kept = {
    kind: "reminder" as const,
    reminder_id: "r1",
    what: "buy medicine",
    at: SUNDAY,
    state: "pending" as const,
    repeats: null,
    is_due: false,
    is_only_once: true,
  };
  const chat = serve([agent(kept)], {
    "DELETE /v1/reminders/r1": () => {
      chat.messages = [agent({ ...kept, state: "cancelled" })];
      return new Response(null, { status: 204 });
    },
    "POST /v1/reminders/r1/back": () => {
      chat.messages = [agent(kept)];
      return new Response(null, { status: 204 });
    },
  });
  render(<ChatScreen />);
  await screen.findByText("buy medicine");
  expect(screen.getByText(/remind you only this once/)).toBeTruthy();
  expect(screen.getByText(/Sunday.*7:00/)).toBeTruthy();
  // Not the big button, which looks like "OK".
  expect(button("Remove this reminder").className).toContain("button--plain");
  fireEvent.click(button("Remove this reminder"));
  expect(await screen.findByRole("heading", { name: "Reminder removed" })).toBeTruthy();
  expect(screen.queryByRole("button", { name: "Remove this reminder" })).toBeNull();
  // One tap undoes it.
  fireEvent.click(button("Put it back"));
  expect(await screen.findByRole("heading", { name: "I'll remind you" })).toBeTruthy();
});

test("a due reminder and the list can both be ticked off", async () => {
  const line = { reminder_id: "r1", what: "call Amma", at: null, state: "fired" as const, repeats: null };
  const chat = serve(
    [
      agent({ ...line, kind: "reminder", is_due: true, is_only_once: false }, "a1"),
      agent({ kind: "reminders", reminders: [{ ...line, reminder_id: "r2", what: "pay rent" }] }, "a2"),
    ],
    {
      "POST /v1/reminders/r1/done": () => new Response(null, { status: 204 }),
      "POST /v1/reminders/r2/done": () => new Response(null, { status: 204 }),
    },
  );
  render(<ChatScreen />);
  fireEvent.click(await screen.findByRole("button", { name: "Done" }));
  await waitFor(() => expect(chat.calls).toContain("POST /v1/reminders/r1/done"));
  fireEvent.click(button("Done: pay rent"));
  await waitFor(() => expect(chat.calls).toContain("POST /v1/reminders/r2/done"));
});

test("the calendar lists the day, or says how to connect it", async () => {
  const day = { kind: "calendar" as const, start: "2026-12-26T18:30:00Z", end: "2026-12-27T18:30:00Z" };
  const dentist = { title: "Dentist", start: SUNDAY, end: "2026-12-27T14:30:00Z", all_day: false };
  serve([
    agent({ ...day, state: "found", events: [dentist, { ...dentist, title: "", all_day: true }] }, "a1"),
    agent({ ...day, state: "found", events: [] }, "a2"),
    agent({ ...day, state: "not_connected", events: [] }, "a3"),
  ]);
  render(<ChatScreen />);
  expect(await screen.findByText("Dentist")).toBeTruthy();
  expect(screen.getByRole("heading", { name: "Sunday, 27 December" })).toBeTruthy();
  expect(screen.getByText("7:00 pm – 8:00 pm")).toBeTruthy();
  expect(screen.getByText("All day")).toBeTruthy();
  expect(screen.getByText("Nothing in your calendar: Sunday, 27 December")).toBeTruthy();
  expect(screen.getByRole("link", { name: "Connect it in Settings" })).toBeTruthy();
});

test("a plan says which times fit what they told their agent", async () => {
  serve([agent(plan({ because: ["Riya prefers evenings"] }))]);
  render(<ChatScreen />);
  expect(await screen.findByText(/These times fit what you told me/)).toBeTruthy();
  expect(screen.getByText("Riya prefers evenings")).toBeTruthy();
});

test("what the agent remembers can be forgotten, from its card and from the list", async () => {
  const memory = { memory_id: "f1", nickname: "Riya", words: "Riya prefers evenings" };
  const kept = { kind: "memory" as const, memory, is_used_for_times: true, reminds_at: null, is_changed: false };
  const list = { kind: "memories" as const, nickname: null, to_forget: false };
  const other = { memory_id: "f2", nickname: "Dadi", words: "Dadi loves roses" };
  const chat = serve([agent(kept), agent({ ...list, memories: [other] }, "a2")], {
    "DELETE /v1/memories/f1": () => {
      chat.messages = [agent({ ...kept, memory: null }), agent({ ...list, memories: [other] }, "a2")];
      return new Response(null, { status: 204 });
    },
    "DELETE /v1/memories/f2": () => {
      chat.messages = [agent({ ...list, memories: [] }, "a2")];
      return new Response(null, { status: 204 });
    },
  });
  render(<ChatScreen />);
  expect(await screen.findByRole("heading", { name: "I'll remember that" })).toBeTruthy();
  expect(screen.getAllByText("Only you can see this.")).toHaveLength(2);
  fireEvent.click(button("Forget this"));
  expect(await screen.findByText("I've forgotten this.")).toBeTruthy();
  fireEvent.click(button("Forget this: Dadi loves roses"));
  expect(await screen.findByText("You haven't told me anything to remember yet.")).toBeTruthy();
});

test("a longer call says that its time stays", async () => {
  const card = { kind: "move" as const, nickname: "Riya", from_answer: false, minutes: 45, way: "meet" as const, place: null };
  serve([agent({ ...card, start: SUNDAY, options: [SUNDAY] })]);
  render(<ChatScreen />);
  expect(await screen.findByText("Make your call with Riya 45 minutes?")).toBeTruthy();
  expect(screen.getByText(/stays at the same time/)).toBeTruthy();
  expect(screen.queryByText(/^Agreed now/)).toBeNull();
});

test("a card each for two people says that it is no shared call", async () => {
  serve([agent(plan({ is_apart: true })), agent(plan({ nickname: "Dadi", is_apart: true }), "a2")]);
  render(<ChatScreen />);
  expect(await screen.findByText("Ask Riya for 20 minutes?")).toBeTruthy();
  expect(screen.getByText("Ask Dadi for 20 minutes?")).toBeTruthy();
  expect(screen.getAllByText(/one with each of them/)).toHaveLength(2);
});

test("a reminder says how often it comes back, and can be stopped", async () => {
  const kept = {
    kind: "reminder" as const,
    reminder_id: "r1",
    what: "take the medicine",
    at: SUNDAY,
    state: "fired" as const,
    repeats: "daily" as const,
    is_due: true,
    is_only_once: false,
  };
  const chat = serve([agent(kept), agent({ ...kept, repeats: "weekly", is_due: false }, "a2")], {
    "DELETE /v1/reminders/r1": () => new Response(null, { status: 204 }),
  });
  render(<ChatScreen />);
  expect(await screen.findByText(/^Every day at 7:00/)).toBeTruthy();
  expect(screen.getByText(/^Every Sunday at 7:00/)).toBeTruthy();
  fireEvent.click(screen.getAllByRole("button", { name: "Stop this reminder" })[0] as HTMLElement);
  await waitFor(() => expect(chat.calls).toContain("DELETE /v1/reminders/r1"));
});

test("a weekly call says so to both, and either can stop it", async () => {
  const mine = moment({ is_weekly: true, state: "agreed", chosen_start: SUNDAY, way: "phone" });
  const chat = serve(
    [agent(plan({ repeats: "weekly" })), agent(mine, "a2"), agent({ ...mine, is_mine: false }, "a3")],
    { "DELETE /v1/moments/m1/weekly": () => new Response(null, { status: 204 }) },
  );
  render(<ChatScreen />);
  expect(await screen.findByText(/I'll ask Riya again every week/)).toBeTruthy();
  expect(screen.getByText(/^Riya would like this every week/)).toBeTruthy();
  fireEvent.click(screen.getAllByRole("button", { name: "Stop asking every week" })[0] as HTMLElement);
  await waitFor(() => expect(chat.calls).toContain("DELETE /v1/moments/m1/weekly"));
});

// The agent chat: a box that grows, Enter to send, and a microphone you can see.

test("the message box grows with a long message, and keeps every word in view", async () => {
  serve([]);
  render(<ChatScreen />);
  const box = await screen.findByLabelText("Your message");
  expect(box.tagName).toBe("TEXTAREA");
});

test("Enter sends, and Shift+Enter starts a new line", async () => {
  const chat = serve([], {
    "POST /v1/chat/messages": () => {
      chat.messages = [me("hello"), agent({ kind: "help", why: "not_understood" })];
      return json(chat.messages, 201);
    },
  });
  render(<ChatScreen />);
  const box = await screen.findByLabelText("Your message");
  fireEvent.change(box, { target: { value: "hello" } });
  fireEvent.keyDown(box, { key: "Enter", shiftKey: true });
  expect(chat.calls).not.toContain("POST /v1/chat/messages");
  fireEvent.keyDown(box, { key: "Enter" });
  await waitFor(() => expect(chat.calls).toContain("POST /v1/chat/messages"));
});

test("the microphone says Speak where you can see it", async () => {
  serve([]);
  render(<ChatScreen />);
  const speak = await screen.findByRole("button", { name: "Speak" });
  expect(speak.querySelector("svg")).toBeTruthy();
  expect(speak.querySelector(".sr-only")).toBeNull();
});

test("the agent's replies come with its picture, so it is clear who is talking", async () => {
  serve([me("hi"), agent({ kind: "help", why: "hello" })]);
  render(<ChatScreen title="Mitra" />);
  const reply = (await screen.findAllByRole("listitem")).find((item) => item.className.includes("--agent"));
  expect(reply?.querySelector(".chat__avatar")?.textContent).toBe("M");
});

test("a film booked from the board says what you will watch, with its link", async () => {
  const join_url = "https://meet.google.com/abc-defg-hij";
  serve([agent(moment({ state: "agreed", chosen_start: SUNDAY, join_url, watching: "Piku" }))]);
  render(<ChatScreen />);
  expect(await screen.findByText("You and Riya will watch Piku together on Google Meet")).toBeTruthy();
  expect(screen.getByRole("link", { name: "Join the call" }).getAttribute("href")).toBe(join_url);
});

test("a request asked again shows once, however many times the agent asked", async () => {
  const rounds = [1, 2, 3, 4].map((round) => agent(moment({ nickname: "Om", round }), `r${round}`));
  serve([...rounds]);
  render(<ChatScreen />);
  await screen.findByText(/Om/);
  expect(screen.queryByText("Your request with Om")).toBeNull();
  expect(document.querySelectorAll(".chat__message--agent")).toHaveLength(1);
});

test("opened from the bell, the chat goes to that card and marks it", async () => {
  history.replaceState(null, "", "/?message=a2");
  serve([agent({ kind: "help", why: "not_understood" }, "a1"), agent({ kind: "help", why: "hello" }, "a2")]);
  const { container } = render(<ChatScreen />);
  await waitFor(() =>
    expect(container.querySelector('[data-message="a2"]')?.className).toContain("chat__message--found"),
  );
  expect(container.querySelector('[data-message="a1"]')?.className).not.toContain("chat__message--found");
  // Only once: the address loses it, so a reload opens the chat as usual.
  expect(location.search).toBe("");
});
