import { fireEvent, cleanup, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, expect, test, vi } from "vitest";
import { Scrapbook } from "../src/features/home/Scrapbook";
import { Coverflow } from "../src/features/home/Coverflow";
import type { Recommendation } from "../src/features/home/data";
import { EmptyPage } from "../src/features/home/EmptyPage";
import { ExplorePage } from "../src/features/home/ExplorePage";
import { FamilyWeek } from "../src/features/home/FamilyWeek";
import { Home } from "../src/features/home/Home";
import { MemoriesPage } from "../src/features/home/MemoriesPage";
import { WordsProvider, wordsFor } from "../src/voice/words";
import { json } from "./media";

const SUNDAY = "2026-12-27T13:30:00Z"; // 7 pm in India
const PEOPLE = [
  { id: "p1", nickname: "Riya", next_call: SUNDAY },
  { id: "p2", nickname: "Dadi", next_call: null },
  { id: "p3", nickname: "Nana", next_call: null },
];
const CALL = {
  moment_id: "m1",
  nickname: "Riya",
  start: SUNDAY,
  minutes: 20,
  way: "meet",
  is_mine: true,
  join_url: "https://meet.google.com/abc-defg-hij",
};
const REMINDERS = [
  { id: "r1", what: "buy milk", at: SUNDAY },
  { id: "r2", what: "send the photos", at: null },
];

let home: object;
let calls: string[];
let isDown: boolean;
let nudges: object[];
let messages: object[];
let calendar: object;
let events: object[] | null;
let offers: object[];
/** What the server says the agent keeps, or null for a server that cannot list it. */
let kept: object[] | null;
let board: object;

const agent = (id: string, card: unknown) => ({
  id,
  author: "agent",
  words: null,
  voice_url: null,
  duration_ms: null,
  card,
  created_at: "2026-12-26T10:00:00Z",
});

const moment = (state: string, changes: object = {}) => ({
  kind: "moment",
  moment_id: "m9",
  nickname: "Meera",
  is_mine: false,
  has_app: true,
  minutes: 20,
  way: "meet",
  state,
  moved_from: null,
  round: 1,
  is_again: false,
  agent_may_agree: false,
  options: [],
  chosen_start: null,
  join_url: null,
  thought: null,
  thought_id: null,
  ...changes,
});

beforeEach(() => {
  home = { people: PEOPLE, next_call: CALL, reminders: REMINDERS };
  calls = [];
  isDown = false;
  nudges = [];
  messages = [];
  calendar = { is_available: true, is_connected: false, email: null };
  events = [];
  offers = [];
  kept = [];
  board = { items: [], shared: [], linked: [] };
  vi.stubGlobal("fetch", async (path: string, init?: RequestInit) => {
    calls.push(`${init?.method ?? "GET"} ${path}`);
    if (init?.method === "DELETE" && /^\/v1\/(moments\/[^/]+\/weekly|memories\/[^/]+)$/.test(path)) {
      return new Response(null, { status: 204 });
    }
    if (path === "/v1/people") return json([{ id: "p2" }]);
    if (path === "/v1/nudges") return json(nudges);
    if (path.startsWith("/v1/chat/messages")) return json(messages);
    if (path === "/v1/calendar") return json(calendar);
    if (path.startsWith("/v1/calendar/events?")) {
      return events ? json(events) : json({ detail: "down" }, 503);
    }
    if (path === "/v1/home") return isDown ? json({ detail: "down" }, 500) : json(home);
    if (path === "/v1/board") return json(board);
    if (path === "/v1/memories") return kept ? json(kept) : json({ detail: "no" }, 404);
    if (path === "/v1/home/free-now") return json(offers);
    if (path === "/v1/home/free-now/p1") {
      const until = new Date(Date.now() + 600000).toISOString();
      offers = init?.method === "PUT" ? [{ person_id: "p1", until, together_until: null }] : [];
      return new Response(null, { status: 204 });
    }
    if (path === "/v1/reminders/r1/done") {
      home = { ...home, reminders: REMINDERS.slice(1) };
      return new Response(null, { status: isDown ? 500 : 204 });
    }
    return json([]);
  });
});

function open(entry: string | { pathname: string; state: unknown } = "/") {
  render(
    <MemoryRouter initialEntries={[entry]}>
      <WordsProvider value={wordsFor("en")}>
        <Routes>
          <Route path="/" element={<Home name="Om" agentName="Mitra" />} />
          <Route path="/explore" element={<ExplorePage />} />
          <Route path="/memories" element={<MemoriesPage />} />
          <Route path="/settings" element={<p>Settings page</p>} />
        </Routes>
      </WordsProvider>
    </MemoryRouter>,
  );
}

test("greets you, and shows the people your agent knows", async () => {
  open();
  expect(await screen.findByRole("heading", { name: "Who would you like to talk to?" })).toBeTruthy();
  const people = within(screen.getByRole("radiogroup", { name: "Your people" }));
  // Filed A to Z, as an address book is.
  expect(people.getAllByRole("radio").map((entry) => entry.getAttribute("aria-label"))).toEqual(["Dadi", "Nana", "Riya"]);
});

test("a button goes back to the top, once you have scrolled down", async () => {
  const scrollTo = vi.spyOn(window, "scrollTo").mockImplementation(() => {});
  open();
  expect(screen.queryByRole("button", { name: "Back to top" })).toBeNull();
  vi.stubGlobal("scrollY", window.innerHeight + 1);
  fireEvent.scroll(window);
  await userEvent.click(await screen.findByRole("button", { name: "Back to top" }));
  expect(scrollTo).toHaveBeenCalledWith(expect.objectContaining({ top: 0 }));
  vi.stubGlobal("scrollY", 0);
  fireEvent.scroll(window);
  expect(screen.queryByRole("button", { name: "Back to top" })).toBeNull();
});

test("only the people you added yourself can be edited", async () => {
  open();
  await userEvent.click(await screen.findByRole("radio", { name: "Dadi" }));
  expect(screen.getByRole("link", { name: "Edit Dadi" }).getAttribute("href")).toBe("/people/p2");
  await userEvent.click(screen.getByRole("radio", { name: "Riya" }));
  expect(screen.queryByRole("link", { name: /^Edit/ })).toBeNull();
});

test("each letter heads its entries, and the index jumps to them", async () => {
  open();
  await screen.findByRole("radio", { name: "Riya" });
  await userEvent.click(screen.getByRole("button", { name: "N", hidden: true }));
  expect(screen.getByRole("radio", { name: "Nana" }).getAttribute("aria-checked")).toBe("true");
});

test("the book starts on the person you will talk to soonest", async () => {
  open();
  const riya = await screen.findByRole("radio", { name: "Riya" });
  expect(riya.getAttribute("aria-checked")).toBe("true");
});

test("choosing someone puts them in focus, and scheduling asks the agent in the chat", async () => {
  open();
  await userEvent.click(await screen.findByRole("radio", { name: "Riya" }));
  expect(screen.getByRole("radio", { name: "Riya" }).getAttribute("aria-checked")).toBe("true");
  // Once in the focus panel, and once beside her name in the book.
  expect(screen.getAllByText(/^Call on Sunday/)).toHaveLength(2);

  await userEvent.click(screen.getByRole("button", { name: "Schedule a call" }));
  const box = screen.getByLabelText("Your message") as HTMLTextAreaElement;
  expect(box.value).toBe("I want to talk to Riya this week");
  expect(document.activeElement).toBe(box);
});

test("the arrow keys move along the book, and go round at the end", async () => {
  open();
  const first = await screen.findByRole("radio", { name: "Riya" });
  first.focus();
  await userEvent.click(first);
  await userEvent.keyboard("{ArrowDown}");
  expect(screen.getByRole("radio", { name: "Dadi" }).getAttribute("aria-checked")).toBe("true");
});

test("the next call can be joined from here", async () => {
  open();
  expect(await screen.findByText(/^Call with Riya at 7:00/)).toBeTruthy();
  expect(screen.getByText("20 minutes on Google Meet")).toBeTruthy();
  expect(screen.getByRole("link", { name: "Join the call" })).toHaveProperty("href", CALL.join_url);
});

test("a phone call says who rings", async () => {
  home = { ...home, next_call: { ...CALL, way: "phone", is_mine: false, join_url: null } };
  open();
  expect(await screen.findByText("Riya will call you then.")).toBeTruthy();
});

test("a reminder that is ticked off is done on the server too", async () => {
  open();
  const heading = await screen.findByRole("heading", { name: "Reminders" });
  const section = within(heading.closest("section") as HTMLElement);
  expect(section.getByRole("status").textContent).toBe("2 reminders are waiting.");
  await userEvent.click(section.getByRole("checkbox", { name: /Done: buy milk/ }));
  await waitFor(() => expect(section.queryByText("buy milk")).toBeNull());
  expect(calls).toContain("POST /v1/reminders/r1/done");
  expect(section.getByRole("status").textContent).toBe("1 reminder is waiting.");
});

test("a reminder comes back when ticking it off did not work", async () => {
  open();
  const box = await screen.findByRole("checkbox", { name: /Done: buy milk/ });
  isDown = true;
  await userEvent.click(box);
  expect(await screen.findByText("That didn't work. Please try again.")).toBeTruthy();
  expect((box as HTMLInputElement).checked).toBe(false);
});

test("someone with nobody in the app yet still gets a calm home screen", async () => {
  home = { people: [], next_call: null, reminders: [] };
  open();
  expect(await screen.findByText(/Start with one person/)).toBeTruthy();
  expect(screen.getByRole("link", { name: "Add someone" }).getAttribute("href")).toBe("/people/new");
  expect(screen.getByText("No call is planned. Ask your agent to find a time.")).toBeTruthy();
  // Books, films and memories have pages of their own, not a place on this one.
  for (const title of ["Something to talk about", "Worth remembering"]) {
    expect(screen.queryByRole("heading", { name: title })).toBeNull();
  }
});

test("the chat works when the rest can't be loaded", async () => {
  isDown = true;
  open();
  await userEvent.type(await screen.findByLabelText("Your message"), "hello");
  expect(await screen.findByText("We can't load your people and reminders right now.")).toBeTruthy();
  isDown = false;
  await userEvent.click(screen.getByRole("button", { name: "Try again" }));
  expect(await screen.findByRole("radio", { name: "Riya" })).toBeTruthy();
});

// These two wait for their data, and are not on the home screen until then.

const cover = (id: string, kind: "book" | "film", title: string, from: string): Recommendation => ({
  id,
  kind,
  title,
  byline: "Someone",
  year: 1958,
  from,
  line: "A line",
  tone: "ink",
});

test("the covers can be filtered, and a suggestion starts a call with who made it", async () => {
  const onSchedule = vi.fn();
  const items = [
    cover("c1", "film", "The Lunchbox", "Meera"),
    cover("c2", "book", "The Guide", "Dadi"),
  ];
  render(
    <WordsProvider value={wordsFor("en")}>
      <Coverflow
        items={items}
        action={({ from }) => <button onClick={() => onSchedule(from)}>Schedule a call with {from}</button>}
      />
    </WordsProvider>,
  );
  await userEvent.click(screen.getByRole("tab", { name: "Books" }));
  expect(screen.getAllByRole("button", { name: /^The Guide/ })).toHaveLength(1);
  expect(screen.queryByRole("button", { name: /^The Lunchbox/ })).toBeNull();
  await userEvent.click(screen.getByRole("button", { name: "Schedule a call with Dadi" }));
  expect(onSchedule).toHaveBeenCalledWith("Dadi");
});

test("every page of the scrapbook says who it is about and what was said", () => {
  const files = ["Dadi", "Kabir"].map((label) => ({ id: label, label, text: `About ${label}` }));
  render(
    <WordsProvider value={wordsFor("en")}>
      <Scrapbook files={files} />
    </WordsProvider>,
  );
  for (const label of ["Dadi", "Kabir"]) {
    expect(within(screen.getByRole("listitem", { name: label })).getByText(`About ${label}`)).toBeTruthy();
  }
  // Nothing here can be forgotten, so there is no button for it.
  expect(screen.queryByRole("button", { name: /^Forget this/ })).toBeNull();
});

// The bar, the pages, the calendar, the updates and when people are free.

test("the bar links to each page, and marks the one you are on", async () => {
  open();
  const bar = within(await screen.findByRole("navigation", { name: "Main" }));
  expect(bar.getAllByRole("link").map((link) => link.textContent)).toEqual([
    "Home",
    "Explore",
    "Board",
    "Memories",
    "Settings",
  ]);
  expect(bar.getByRole("link", { name: "Home" }).getAttribute("aria-current")).toBe("page");
  await userEvent.click(bar.getByRole("link", { name: "Explore" }));
  expect(await screen.findByRole("heading", { name: "Something to talk about" })).toBeTruthy();
  const here = within(screen.getByRole("navigation", { name: "Main" })).getByRole("link", { name: "Explore" });
  expect(here.getAttribute("aria-current")).toBe("page");
});

test("the main page keeps to calls, your calendar and when people are free", async () => {
  open();
  await screen.findByRole("heading", { name: "Who would you like to talk to?" });
  expect(screen.queryByRole("heading", { name: "Something to talk about" })).toBeNull();
  expect(screen.queryByRole("heading", { name: "Worth remembering" })).toBeNull();
  expect(await screen.findByRole("heading", { name: "Your calendar" })).toBeTruthy();
  expect(screen.getByRole("heading", { name: "Free now" })).toBeTruthy();
});

test("without a linked calendar it says to link one, and the button is there", async () => {
  open();
  expect(await screen.findByText(/^Link your Google Calendar to see/)).toBeTruthy();
  expect(screen.queryByText("Nothing planned")).toBeNull();
  expect(screen.getByRole("button", { name: "Connect Google Calendar" })).toBeTruthy();
});

test("where the server cannot link calendars, it says so and offers no button", async () => {
  calendar = { is_available: false, is_connected: false, email: null };
  open();
  expect(await screen.findByText("Linking a calendar isn't set up on this server yet.")).toBeTruthy();
  expect(screen.queryByRole("button", { name: "Connect Google Calendar" })).toBeNull();
});

test("if the calendar cannot be asked about, the panel says so instead of vanishing", async () => {
  const before = globalThis.fetch;
  vi.stubGlobal("fetch", async (path: string, init?: RequestInit) =>
    path === "/v1/calendar" ? new Response("not found", { status: 404 }) : before(path, init),
  );
  open();
  expect(await screen.findByText("We can't reach your calendar right now.")).toBeTruthy();
  expect(screen.getByRole("button", { name: "Try again" })).toBeTruthy();
});

test("free now is private to a linked person and can be stopped", async () => {
  home = { people: [{ ...PEOPLE[0], has_app: true }, PEOPLE[1]], reminders: [], next_call: null };
  open();
  const wall = within(await screen.findByRole("region", { name: "Free now" }));
  expect(wall.queryByText("Dadi")).toBeNull();
  await userEvent.click(await wall.findByRole("button", { name: "Share with Riya" }));
  expect(calls).toContain("PUT /v1/home/free-now/p1");
  const stop = await wall.findByRole("button", { name: "Stop sharing with Riya" });
  expect(wall.queryByText(/Both free/)).toBeNull();
  await userEvent.click(stop);
  expect(calls).toContain("DELETE /v1/home/free-now/p1");
  expect(await wall.findByRole("button", { name: "Share with Riya" })).toBeTruthy();
});

test("a mutual opening lets me ask for a call without sending anything", async () => {
  home = { people: [{ ...PEOPLE[0], has_app: true }], reminders: [], next_call: null };
  const until = new Date(Date.now() + 600000).toISOString();
  offers = [{ person_id: "p1", until, together_until: until }];
  open();
  await userEvent.click(await screen.findByRole("button", { name: "Ask to call Riya" }));
  await waitFor(() => expect((screen.getByLabelText("Your message") as HTMLInputElement).value).toBe("Call Riya now"));
  expect(calls).not.toContain("POST /v1/chat/messages");
});

test("if the other person stopped sharing, a stale match cannot start a call", async () => {
  home = { people: [{ ...PEOPLE[0], has_app: true }], reminders: [], next_call: null };
  const until = new Date(Date.now() + 600000).toISOString();
  offers = [{ person_id: "p1", until, together_until: until }];
  open();
  const ask = await screen.findByRole("button", { name: "Ask to call Riya" });
  offers = [{ person_id: "p1", until, together_until: null }];
  await userEvent.click(ask);
  await waitFor(() => expect(screen.queryByText(/Both free/)).toBeNull());
  expect((screen.getByLabelText("Your message") as HTMLInputElement).value).toBe("");
  expect(screen.getByRole("button", { name: "Stop sharing with Riya" })).toBeTruthy();
});

test("text and photo news stay out of Updates", async () => {
  messages = [
    agent("a1", { kind: "thought", nickname: "Dadi", is_mine: false, has_app: true, thought: { kind: "text" }, thought_id: null }),
    agent("a2", { kind: "thought", nickname: "Riya", is_mine: false, has_app: true, thought: { kind: "photo" }, thought_id: null }),
  ];
  open();
  const panel = (await screen.findByRole("heading", { name: /^Updates/ })).closest("section")!;
  expect(within(panel).queryByText("Dadi wrote to you")).toBeNull();
  expect(within(panel).queryByText("Riya sent you a photo")).toBeNull();
});

test("updates show what came in from others, newest first, and a nudge can start a call", async () => {
  nudges = [
    { id: "n1", person_name: "Dadi", reason: "You have not spoken to Dadi in a while", state: "pending" },
    { id: "n2", person_name: "Nana", reason: "Old one", state: "dismissed" },
  ];
  messages = [
    agent("a1", { kind: "thought", nickname: "Nana", is_mine: false, has_app: true, thought: { kind: "voice" }, thought_id: null }),
    agent("a2", moment("asking")),
  ];
  open();
  const updates = (await screen.findByRole("heading", { name: /^Updates/ })).closest("section") as HTMLElement;
  await waitFor(() => expect(within(updates).getAllByRole("listitem").length).toBeGreaterThan(0));
  const items = within(updates).getAllByRole("listitem").map((item) => item.textContent ?? "");
  expect(items[0]).toContain("You have not spoken to Dadi in a while");
  expect(items[1]).toContain("Meera would like to talk for 20 minutes");
  expect(items.join(" ")).not.toContain("Nana sent you a voice note");
  expect(items.some((text) => text.includes("Old one"))).toBe(false);

  // The real nudge comes first. The sample one after it has the same button.
  await userEvent.click(within(updates).getAllByRole("button", { name: "Set up a call" })[0] as HTMLElement);
  expect((screen.getByLabelText("Your message") as HTMLTextAreaElement).value).toBe(
    "I want to talk to Dadi this week",
  );
});

test("a written reply stays out of Updates", async () => {
  messages = [
    agent("a1", { kind: "thought", nickname: "Nana", is_mine: false, has_app: true, thought: { kind: "text" }, thought_id: null }),
  ];
  open();
  const panel = (await screen.findByRole("heading", { name: /^Updates/ })).closest("section")!;
  expect(within(panel).queryByText("Nana wrote to you")).toBeNull();
});

test("the examples only name people who are there", async () => {
  home = { people: [], next_call: null, reminders: [] };
  open();
  expect(await screen.findByRole("button", { name: /^Remind me to buy medicine/ })).toBeTruthy();
  expect(screen.queryByRole("button", { name: /^I want to talk to/ })).toBeNull();
  cleanup();

  home = { people: [{ id: "p7", nickname: "Ammi", next_call: null }], next_call: null, reminders: [] };
  open();
  expect(await screen.findByRole("button", { name: "I want to talk to Ammi this week" })).toBeTruthy();
  expect(screen.getByRole("button", { name: "Ammi se Sunday ko baat karni hai" })).toBeTruthy();
});

test("a call that was cancelled or moved is shown once, as its latest state", async () => {
  messages = [agent("a1", moment("asking")), agent("a2", moment("agreed", { is_mine: true }))];
  open();
  await screen.findByRole("heading", { name: "Reminders" });
  expect(screen.queryByText("Meera would like to talk for 20 minutes")).toBeNull();
});

test("with nothing real yet, the updates show a few samples, so the panel is never bare", async () => {
  open();
  const updates = (await screen.findByRole("heading", { name: /^Updates/ })).closest("section") as HTMLElement;
  expect(within(updates).getByText("You haven't spoken to Dadi in a while")).toBeTruthy();
  expect(within(updates).getByText("Kabir would like to talk for 30 minutes")).toBeTruthy();
  expect(within(updates).queryByText("Nana sent you a voice note")).toBeNull();
});

test("real updates come before the samples", async () => {
  messages = [agent("a1", moment("asking"))];
  open();
  const updates = (await screen.findByRole("heading", { name: /^Updates/ })).closest("section") as HTMLElement;
  await waitFor(() => expect(within(updates).getByText("Meera would like to talk for 20 minutes")).toBeTruthy());
  const items = within(updates).getAllByRole("listitem").map((item) => item.textContent ?? "");
  expect(items[0]).toContain("Meera would like to talk for 20 minutes");
  expect(items.at(-1)).toContain("Kabir would like to talk");
});

test("something another page sent you here to ask is put in the chat once", async () => {
  open({ pathname: "/", state: { draft: "I want to talk to Meera this week" } });
  const box = (await screen.findByLabelText("Your message")) as HTMLTextAreaElement;
  await waitFor(() => expect(box.value).toBe("I want to talk to Meera this week"));
});

test("explore: the covers can be filtered", async () => {
  open("/explore");
  await screen.findByRole("heading", { name: "Something to talk about" });
  await userEvent.click(screen.getByRole("tab", { name: "Books" }));
  expect(screen.getAllByRole("button", { name: /^The Guide/ })).toHaveLength(1);
  expect(screen.queryByRole("button", { name: /^The Lunchbox/ })).toBeNull();
  expect(screen.getAllByRole("tab").filter((tab) => tab.getAttribute("aria-selected") === "true")).toHaveLength(1);
});

test("explore: asking for a call goes back to the chat with it written out", async () => {
  open("/explore");
  await userEvent.click(await screen.findByRole("button", { name: /^Schedule a call with/ }));
  expect(await screen.findByRole("heading", { name: "Who would you like to talk to?" })).toBeTruthy();
  const box = (await screen.findByLabelText("Your message")) as HTMLTextAreaElement;
  await waitFor(() => expect(box.value).toMatch(/^I want to talk to \w+ this week$/));
});

test("memories: each one is a page in the scrapbook, with who it is about written on it", async () => {
  open("/memories");
  const book = await screen.findByRole("region", { name: "Because the little things matter." });
  const kabir = within(book).getByRole("listitem", { name: "Kabir" });
  expect(within(kabir).getByText(/Kabir played his first full taal/)).toBeTruthy();
});

test("the notes your agent has made are on the main page", async () => {
  open();
  const notes = (await screen.findByRole("heading", { name: "Notes" })).closest("section") as HTMLElement;
  expect(within(notes).getByText("Dadi likes calls after 5:00 pm")).toBeTruthy();
  expect(within(notes).getByText("About Kabir")).toBeTruthy();
});

test("a page with nothing on it yet says so", () => {
  render(
    <WordsProvider value={wordsFor("en")}>
      <EmptyPage title="Worth remembering" body="Nothing here yet." />
    </WordsProvider>,
  );
  expect(screen.getByRole("heading", { name: "Worth remembering" })).toBeTruthy();
  expect(screen.getByText("Nothing here yet.")).toBeTruthy();
});

test("explore and memories say so when the home data cannot be loaded, instead of going blank", async () => {
  isDown = true;
  for (const path of ["/explore", "/memories"]) {
    open(path);
    expect(await screen.findByText("We can't load your people and reminders right now.")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Try again" })).toBeTruthy();
    cleanup();
  }
});

// What came with the latest merge: weekly calls, repeating reminders, memories, "Did you two talk?".

const TALKED = (answer: "yes" | "no" | null, person = "p9", nickname = "Meera") => ({
  kind: "talked",
  nickname,
  person_id: person,
  language: "en-IN",
  answer,
});

test("a call that repeats every week says so on Up next, and can be stopped there", async () => {
  home = { ...home, next_call: { ...CALL, moment_id: "m1" } };
  messages = [agent("a1", moment("agreed", { moment_id: "m1", nickname: "Riya", is_mine: true, is_weekly: true }))];
  open();
  const heading = await screen.findByRole("heading", { name: "Up next" });
  const section = within(heading.closest("section") as HTMLElement);
  expect(await section.findByText(/Every week: I'll ask Riya again/)).toBeTruthy();

  messages = [agent("a1", moment("agreed", { moment_id: "m1", nickname: "Riya", is_mine: true, is_weekly: false }))];
  await userEvent.click(section.getByRole("button", { name: "Stop asking every week" }));
  await waitFor(() => expect(calls).toContain("DELETE /v1/moments/m1/weekly"));
  await waitFor(() => expect(section.queryByRole("button", { name: "Stop asking every week" })).toBeNull());
});

test("a call that does not repeat has no weekly note", async () => {
  messages = [agent("a1", moment("agreed", { moment_id: "m1", nickname: "Riya", is_mine: true, is_weekly: false }))];
  open();
  const heading = await screen.findByRole("heading", { name: "Up next" });
  expect(within(heading.closest("section") as HTMLElement).queryByText(/Stop asking every week/)).toBeNull();
});

test("after-call questions stay out of Updates before and after answering", async () => {
  messages = [agent("a1", TALKED(null))];
  open();
  const panel = (await screen.findByRole("heading", { name: /^Updates/ })).closest("section")!;
  expect(within(panel).queryByText("Did you and Meera talk? Tell your agent in the chat.")).toBeNull();
  cleanup();
  messages = [agent("a1", TALKED(null)), agent("a2", TALKED("yes"))];
  open();
  const updates = (await screen.findByRole("heading", { name: /^Updates/ })).closest("section") as HTMLElement;
  expect(within(updates).queryByText(/Tell your agent in the chat/)).toBeNull();
});

test("weekly follow-ups stay out of Updates", async () => {
  messages = [
    agent("a1", {
      kind: "plan", nickname: "Dadi", has_app: true, minutes: 20, options: [], words_to_send: null,
      voice_url: null, voice_ms: null, voice_words: null, is_again_this_week: true, repeats: "weekly",
    }),
  ];
  open();
  const panel = (await screen.findByRole("heading", { name: /^Updates/ })).closest("section")!;
  expect(within(panel).queryByText("Your weekly call with Dadi is up again this week")).toBeNull();
});

test("home shows when a reminder is waiting for free time", async () => {
  home = { people: PEOPLE, next_call: CALL, reminders: [{ ...REMINDERS[1], next_free: true }] };
  open();
  expect(await screen.findByText("When you're next free.")).toBeTruthy();
  expect(screen.queryByText("No time set")).toBeNull();
});

test("a reminder that repeats says how often", async () => {
  messages = [agent("a1", { kind: "reminders", reminders: [{ reminder_id: "r1", what: "buy milk", at: SUNDAY, state: "pending", repeats: "weekly" }] })];
  open();
  const heading = await screen.findByRole("heading", { name: "Reminders" });
  const section = within(heading.closest("section") as HTMLElement);
  await waitFor(() => expect(section.getByText(/^Every Sunday/)).toBeTruthy());
});

const MEMORY = (id: string, who: string, words: string, person = "p1", kind = "note") => ({
  memory_id: id, person_id: person, nickname: who, kind, words, created_at: "2026-12-20T10:00:00Z",
});
/** One that was written in Notes, and not told to the agent. */
const WRITTEN = (id: string, who: string, words: string, person = "p1") => MEMORY(id, who, words, person, "written");

test("memories the agent really keeps come first, can be forgotten, and the placeholders still follow", async () => {
  kept = [MEMORY("k1", "Riya", "Riya prefers evenings")];
  open("/memories");
  const book = await screen.findByRole("region", { name: "Because the little things matter." });
  const pages = within(book).getAllByRole("listitem");
  expect(pages[0]?.getAttribute("aria-label")).toBe("Riya");
  // The invented ones are still there, after it.
  expect(within(book).getByRole("listitem", { name: "Kabir" })).toBeTruthy();
  await userEvent.click(screen.getByRole("button", { name: "Forget this: Riya prefers evenings" }));
  await waitFor(() => expect(calls).toContain("DELETE /v1/memories/k1"));
});

test("a memory from long ago still shows, as the list is all of them and not only what the chat still has", async () => {
  // The chat shows its latest messages only, and none of them is about this.
  messages = [agent("a1", { kind: "thought", nickname: "Nana", is_mine: false, has_app: true, thought: { kind: "text" }, thought_id: null })];
  kept = [MEMORY("k9", "Dadi", "Dadi's birthday is on 4 March", "p2")];
  open("/memories");
  // The first file is open already, and it is the real one: the invented Dadi comes after it.
  expect(await screen.findByRole("button", { name: "Forget this: Dadi's birthday is on 4 March" })).toBeTruthy();
});

test("a server that cannot list memories yet still shows what the chat knows of them", async () => {
  kept = null;
  messages = [
    agent("a1", { kind: "memory", memory: { memory_id: "k1", nickname: "Riya", words: "Riya prefers evenings" }, is_used_for_times: true, reminds_at: null, is_changed: false }),
  ];
  open("/memories");
  expect((await screen.findAllByRole("listitem", { name: "Riya" })).length).toBeGreaterThan(0);
  expect(screen.getByRole("button", { name: "Forget this: Riya prefers evenings" })).toBeTruthy();
});

test("a person's file has what you told your agent, what they put on their board, and the next call", async () => {
  kept = [MEMORY("k1", "Riya", "Riya prefers evenings"), MEMORY("k2", "Riya", "Riya's birthday is on 4 March")];
  board = {
    items: [],
    linked: [{ person_id: "p1", nickname: "Riya" }],
    shared: [
      {
        id: "b1", kind: "film", title: "Piku", byline: null, year: null, picture: null, link: null, is_private: false,
        state: "done", rating: 4, review: "Lovely", dedicated_to: "Dadi", created_at: "2026-12-20T10:00:00Z",
        person_id: "p1", nickname: "Riya", me_too: false,
      },
      {
        id: "b2", kind: "music", title: "Tum Hi Ho", byline: null, year: null, picture: null, link: null, is_private: false,
        state: "want", rating: null, review: null, dedicated_to: null, created_at: "2026-12-21T10:00:00Z",
        person_id: "p1", nickname: "Riya", me_too: false,
      },
    ],
  };
  open("/memories");
  // The first is the real one. An invented Riya follows it.
  const file = (await screen.findAllByRole("listitem", { name: "Riya" }))[0] as HTMLElement;
  const card = within(file);
  expect(card.getByText("What you told your agent")).toBeTruthy();
  expect(card.getByText("Riya prefers evenings")).toBeTruthy();
  expect(card.getByText("Riya's birthday is on 4 March")).toBeTruthy();
  expect(card.getByText("What Riya put on their board")).toBeTruthy();
  expect(card.getByText("Watched Piku")).toBeTruthy();
  expect(card.getByText(/★★★★☆ · For Dadi/)).toBeTruthy();
  expect(card.getByText("“Lovely”")).toBeTruthy();
  expect(card.getByText("Wants to listen to Tum Hi Ho")).toBeTruthy();
  expect(card.getByText(/^Next call: /)).toBeTruthy();
  // Only what was told to the agent can be forgotten. What they put up is theirs.
  expect(card.getAllByRole("button", { name: /^Forget this/ })).toHaveLength(2);
});

test("one person gets one file, whoever the things in it came from", async () => {
  kept = [MEMORY("k1", "Riya", "Riya prefers evenings")];
  board = {
    items: [], linked: [],
    shared: [{
      id: "b1", kind: "book", title: "Dune", byline: null, year: null, picture: null, link: null, is_private: false,
      state: "want", rating: null, review: null, dedicated_to: null, created_at: "2026-12-20T10:00:00Z",
      person_id: "p1", nickname: "Riya", me_too: false,
    }],
  };
  vi.stubEnv("VITE_SHOW_SAMPLES", "false");
  try {
    open("/memories");
    await screen.findByRole("listitem", { name: "Riya" });
    expect(screen.getAllByRole("listitem", { name: "Riya" })).toHaveLength(1);
  } finally {
    vi.unstubAllEnvs();
  }
});

test("only a memory the agent really keeps can be forgotten, not a placeholder one", async () => {
  open("/memories");
  await screen.findByRole("listitem", { name: "Kabir" });
  expect(screen.queryByRole("button", { name: /^Forget this/ })).toBeNull();
});

// The switch for sample content: a public build shows nothing invented.

test("with samples off, nothing invented is shown anywhere", async () => {
  vi.stubEnv("VITE_SHOW_SAMPLES", "false");
  try {
    open();
    const updates = (await screen.findByRole("heading", { name: /^Updates/ })).closest("section") as HTMLElement;
    expect(within(updates).getByText("Nothing new right now.")).toBeTruthy();
    expect(screen.getByText("To share when you’re free, first link with someone: choose them above, and tap “Link with…” under their name.")).toBeTruthy();
    expect(screen.getByRole("link", { name: "Explore" })).toBeTruthy();
    expect(screen.getByRole("link", { name: "Memories" })).toBeTruthy();
    // Notes is where you write them, so it is there, and has none of the invented ones in it.
    expect(screen.getByRole("heading", { name: "Notes" })).toBeTruthy();
    expect(screen.getByText(/Nothing noted yet/)).toBeTruthy();
    expect(screen.queryByText("Dadi likes calls after 5:00 pm")).toBeNull();
    cleanup();

    open("/explore");
    expect(await screen.findByText(/When someone you’re linked with puts a film/)).toBeTruthy();
    cleanup();

    open("/memories");
    expect(await screen.findByText(/What your people tell you/)).toBeTruthy();
  } finally {
    vi.unstubAllEnvs();
  }
});

test("with samples off, real memories are still shown, and can still be forgotten", async () => {
  vi.stubEnv("VITE_SHOW_SAMPLES", "false");
  try {
    kept = [MEMORY("k1", "Riya", "Riya prefers evenings")];
    open("/memories");
    expect(await screen.findByRole("listitem", { name: "Riya" })).toBeTruthy();
    expect(screen.queryByRole("listitem", { name: "Kabir" })).toBeNull();
    expect(screen.getByRole("button", { name: "Forget this: Riya prefers evenings" })).toBeTruthy();
  } finally {
    vi.unstubAllEnvs();
  }
});

// The family week: the next seven days, like a calendar on the kitchen wall.

test("the family week starts today and puts each call and reminder on its own day", () => {
  const now = new Date("2026-12-28T04:30:00Z"); // Monday, 10 am in India
  render(
    <WordsProvider value={wordsFor("en")}>
      <FamilyWeek
        now={now}
        friends={[
          { id: "p1", name: "Riya", nextCall: "2026-12-29T13:30:00Z" },
          { id: "p2", name: "Dadi", nextCall: null },
        ]}
        reminders={[{ id: "r1", title: "Call Nana", at: "2026-12-28T13:30:00Z", repeats: null, nextFree: false }]}
      />
    </WordsProvider>,
  );
  const week = screen.getByRole("region", { name: "This week" });
  const days = within(week).getAllByRole("listitem", { name: /day/ });
  expect(days).toHaveLength(7);
  expect(days[0]?.getAttribute("aria-label")).toBe("Today, Monday 28 December");
  expect(within(days[0]!).getByText("Call Nana")).toBeTruthy();
  expect(within(days[1]!).getByText("Riya")).toBeTruthy();
  // Nothing on the other days, and Dadi has no call yet.
  expect(within(days[2]!).queryAllByRole("listitem")).toHaveLength(0);
  expect(within(week).queryByText("Dadi")).toBeNull();
});

test("a quiet week says so gently, and offers who to talk to", () => {
  render(
    <WordsProvider value={wordsFor("en")}>
      <FamilyWeek now={new Date("2026-12-28T04:30:00Z")} friends={[]} reminders={[]} />
    </WordsProvider>,
  );
  expect(screen.getByText("A quiet week so far. Who would you like to talk to?")).toBeTruthy();
});

test("the home screen has the family week", async () => {
  open();
  expect(await screen.findByRole("region", { name: "This week" })).toBeTruthy();
});

test("the scrapbook always has room for one more little thing, which goes to your agent", async () => {
  const onAdd = vi.fn();
  render(
    <WordsProvider value={wordsFor("en")}>
      <Scrapbook files={[{ id: "a", label: "Dadi", text: "Dadi likes evening calls" }]} onAdd={onAdd} />
    </WordsProvider>,
  );
  await userEvent.click(screen.getByRole("button", { name: "Add a little thing" }));
  expect(onAdd).toHaveBeenCalledOnce();
});

test("adding a little thing from memories opens the chat with the start of it written", async () => {
  open("/memories");
  await userEvent.click(await screen.findByRole("button", { name: "Add a little thing" }));
  const box = await screen.findByRole("textbox", { name: "Your message" });
  await waitFor(() => expect((box as HTMLTextAreaElement).value).toBe("Remember that "));
});

// The calendar: Google's own page, asked for our colours, in a warm frame with friendly views.

test("the linked calendar can show the week, what is coming up, or the month", async () => {
  calendar = { is_available: true, is_connected: true, email: "om@example.com" };
  open();
  const week = (await screen.findByTitle("Your Google Calendar, this week")) as HTMLIFrameElement;
  expect(week.src).toContain("mode=WEEK");
  await userEvent.click(screen.getByRole("button", { name: "Agenda" }));
  const agenda = screen.getByTitle("Your Google Calendar, what's coming up") as HTMLIFrameElement;
  expect(agenda.src).toContain("mode=AGENDA");
  expect(screen.getByRole("button", { name: "Agenda" }).getAttribute("aria-pressed")).toBe("true");
  await userEvent.click(screen.getByRole("button", { name: "Month" }));
  expect((screen.getByTitle("Your Google Calendar, this month") as HTMLIFrameElement).src).toContain("mode=MONTH");
});

test("Google is asked to draw the calendar in our warm colours", async () => {
  calendar = { is_available: true, is_connected: true, email: "om@example.com" };
  open();
  const frame = (await screen.findByTitle("Your Google Calendar, this week")) as HTMLIFrameElement;
  expect(frame.src).toContain("bgcolor=%23fbf5ea");
  // Tangerine, the warmest of the colours Google allows for a calendar.
  expect(frame.src).toContain("color=%23F4511E");
});

test("the calendar can be opened in Google Calendar itself", async () => {
  calendar = { is_available: true, is_connected: true, email: "om@example.com" };
  open();
  const link = await screen.findByRole("link", { name: "Open in Google Calendar" });
  expect(link.getAttribute("href")).toBe("https://calendar.google.com/calendar/r");
  expect(link.getAttribute("target")).toBe("_blank");
});

// Notes: write one yourself, about someone in your circle.

const noteBox = () => screen.getByLabelText("Write a note") as HTMLInputElement;

test("you can write a note about someone, and it is sent to be kept", async () => {
  open();
  await screen.findByRole("heading", { name: "Notes" });
  await userEvent.type(noteBox(), "  Dadi likes calls after 5 pm ");
  await userEvent.selectOptions(screen.getByLabelText("About"), "p2");
  expect(screen.getByRole("button", { name: "Add note" })).toHaveProperty("disabled", false);
  const sent = new Promise<string>((resolve) => {
    const before = globalThis.fetch;
    vi.stubGlobal("fetch", async (path: string, init?: RequestInit) => {
      if (path === "/v1/memories" && init?.method === "POST") {
        resolve(String(init.body));
        kept = [WRITTEN("n1", "Dadi", "Dadi likes calls after 5 pm", "p2")];
        return json(kept[0], 201);
      }
      return before(path, init);
    });
  });
  await userEvent.click(screen.getByRole("button", { name: "Add note" }));
  expect(JSON.parse(await sent)).toEqual({ person_id: "p2", words: "Dadi likes calls after 5 pm" });
  // It is on the page at once, and the box is clear for the next.
  expect(await screen.findByText("Dadi likes calls after 5 pm")).toBeTruthy();
  expect(noteBox().value).toBe("");
});

test("nothing is written when there are no words, or nobody to write about", async () => {
  open();
  await screen.findByRole("heading", { name: "Notes" });
  expect(screen.getByRole("button", { name: "Add note" })).toHaveProperty("disabled", true);
  await userEvent.type(noteBox(), "   ");
  expect(screen.getByRole("button", { name: "Add note" })).toHaveProperty("disabled", true);
  cleanup();

  home = { people: [], next_call: null, reminders: [] };
  open();
  expect(await screen.findByText(/first, and then you can write notes about them/)).toBeTruthy();
  expect(screen.queryByLabelText("Write a note")).toBeNull();
});

test("every note has a remove button, and removing one you kept forgets it for good", async () => {
  kept = [WRITTEN("n1", "Riya", "Riya prefers evenings"), WRITTEN("n2", "Dadi", "Dadi likes chai", "p2")];
  open();
  await userEvent.click(await screen.findByRole("button", { name: "Remove: Riya prefers evenings" }));
  await waitFor(() => expect(calls).toContain("DELETE /v1/memories/n1"));
  expect(screen.getByRole("button", { name: "Remove: Dadi likes chai" })).toBeTruthy();
});

test("an invented note has one too, and it only goes from the page, as it was never kept", async () => {
  open();
  await userEvent.click(await screen.findByRole("button", { name: "Remove: Kabir is learning the tabla" }));
  expect(screen.queryByText("Kabir is learning the tabla")).toBeNull();
  expect(calls.some((call) => call.startsWith("DELETE"))).toBe(false);
  expect(screen.getByText("Dadi likes calls after 5:00 pm")).toBeTruthy();
});

test("only the latest few are on the home page", async () => {
  vi.stubEnv("VITE_SHOW_SAMPLES", "false");
  try {
    kept = Array.from({ length: 7 }, (_, at) => WRITTEN(`n${at}`, "Riya", `Something about Riya ${at}`));
    open();
    await screen.findByText("Something about Riya 0");
    expect(screen.getAllByText(/^Something about Riya \d$/)).toHaveLength(4);
    // The rest are in Memories, which is in the bar above, so there is no second way there.
    expect(screen.queryByRole("link", { name: /All your memories/ })).toBeNull();
  } finally {
    vi.unstubAllEnvs();
  }
});

test("a note says whom it is about and when it was written, and shows the first letter of the name", async () => {
  vi.stubEnv("VITE_SHOW_SAMPLES", "false");
  try {
    kept = [WRITTEN("n1", "Dadi", "Dadi likes chai", "p2")];
    open();
    // "About Dadi · 20 Dec", with the year when it was not this year.
    expect(await screen.findByText(/^About Dadi · \d{1,2} \w{3}( \d{4})?$/)).toBeTruthy();
    const item = screen.getByText("Dadi likes chai").closest("li") as HTMLElement;
    expect(within(item).getByText("D")).toBeTruthy();
  } finally {
    vi.unstubAllEnvs();
  }
});

test("Notes shows only what you wrote, and what your agent picked up stays in Memories", async () => {
  vi.stubEnv("VITE_SHOW_SAMPLES", "false");
  try {
    kept = [
      WRITTEN("w1", "Dadi", "Dadi likes chai", "p2"),
      MEMORY("t1", "Dadi", "Dadi prefers evenings", "p2", "good_time"),
      MEMORY("t2", "Riya", "Riya's birthday is on 4 March", "p1", "note"),
    ];
    open();
    expect(await screen.findByText("Dadi likes chai")).toBeTruthy();
    const notes = within(screen.getByRole("heading", { name: "Notes" }).closest("section") as HTMLElement);
    expect(notes.queryByText("Dadi prefers evenings")).toBeNull();
    expect(notes.queryByText("Riya's birthday is on 4 March")).toBeNull();
    cleanup();

    open("/memories");
    const file = (await screen.findAllByRole("listitem", { name: "Dadi" }))[0] as HTMLElement;
    const card = within(file);
    // Two parts, each its own: what you wrote, and what you told your agent.
    expect(card.getByText("What you wrote")).toBeTruthy();
    expect(card.getByText("What you told your agent")).toBeTruthy();
    expect(card.getByText("Dadi likes chai")).toBeTruthy();
    expect(card.getByText("Dadi prefers evenings")).toBeTruthy();
    expect(card.getAllByRole("button", { name: /^Forget this/ })).toHaveLength(2);
  } finally {
    vi.unstubAllEnvs();
  }
});
