import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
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
  vi.stubGlobal("fetch", async (path: string, init?: RequestInit) => {
    calls.push(`${init?.method ?? "GET"} ${path}`);
    if (init?.method === "DELETE" && /^\/v1\/(moments\/[^/]+\/weekly|memories\/[^/]+)$/.test(path)) {
      return new Response(null, { status: 204 });
    }
    if (path === "/v1/nudges") return json(nudges);
    if (path === "/v1/chat/messages") return json(messages);
    if (path === "/v1/calendar") return json(calendar);
    if (path === "/v1/home") return isDown ? json({ detail: "down" }, 500) : json(home);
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
  const box = screen.getByLabelText("Your message") as HTMLInputElement;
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
  expect(await screen.findByText(/You haven't added anyone yet/)).toBeTruthy();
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
      <Coverflow items={items} onSchedule={onSchedule} />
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
  expect(screen.getByRole("heading", { name: "When people are free" })).toBeTruthy();
});

test("without a linked calendar it says to link one, and the button is there", async () => {
  open();
  expect(await screen.findByText(/^Link your Google Calendar to see/)).toBeTruthy();
  expect(screen.queryByTitle("Your Google Calendar, this week")).toBeNull();
  expect(screen.getByRole("button", { name: "Connect Google Calendar" })).toBeTruthy();
});

test("with a linked calendar the week is shown from Google", async () => {
  calendar = { is_available: true, is_connected: true, email: "om@example.com" };
  open();
  const frame = (await screen.findByTitle("Your Google Calendar, this week")) as HTMLIFrameElement;
  expect(frame.src).toContain("calendar.google.com/calendar/embed");
  expect(frame.src).toContain("src=om%40example.com");
  expect(screen.queryByRole("button", { name: "Connect Google Calendar" })).toBeNull();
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

test("tapping a time someone is free asks for exactly that time", async () => {
  open();
  const wall = (await screen.findByRole("heading", { name: "When people are free" })).closest("section") as HTMLElement;
  expect(within(wall).getByText("Riya")).toBeTruthy();
  await userEvent.click(within(wall).getAllByRole("button")[0] as HTMLElement);
  expect((screen.getByLabelText("Your message") as HTMLInputElement).value).toMatch(
    /^I want to talk to Riya on \w+, \d+ \w+, \d+:\d\d (am|pm)$/,
  );
});

test("updates show what came in from others, newest first, and a nudge can start a call", async () => {
  nudges = [
    { id: "n1", person_name: "Dadi", reason: "You have not spoken to Dadi in a while", state: "pending" },
    { id: "n2", person_name: "Nana", reason: "Old one", state: "dismissed" },
  ];
  messages = [
    agent("a1", { kind: "thought", nickname: "Nana", is_mine: false, has_app: true, thought: {}, thought_id: null }),
    agent("a2", moment("asking")),
  ];
  open();
  const updates = (await screen.findByRole("heading", { name: /^Updates/ })).closest("section") as HTMLElement;
  await waitFor(() => expect(within(updates).getAllByRole("listitem").length).toBeGreaterThan(0));
  const items = within(updates).getAllByRole("listitem").map((item) => item.textContent ?? "");
  expect(items[0]).toContain("You have not spoken to Dadi in a while");
  expect(items[1]).toContain("Meera would like to talk for 20 minutes");
  expect(items[2]).toContain("Nana sent you a voice note");
  expect(items.some((text) => text.includes("Old one"))).toBe(false);

  // The real nudge comes first. The sample one after it has the same button.
  await userEvent.click(within(updates).getAllByRole("button", { name: "Set up a call" })[0] as HTMLElement);
  expect((screen.getByLabelText("Your message") as HTMLInputElement).value).toBe(
    "I want to talk to Dadi this week",
  );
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
  expect(within(updates).getByText("Nana sent you a voice note")).toBeTruthy();
});

test("real updates come before the samples", async () => {
  messages = [agent("a1", moment("asking"))];
  open();
  const updates = (await screen.findByRole("heading", { name: /^Updates/ })).closest("section") as HTMLElement;
  await waitFor(() => expect(within(updates).getByText("Meera would like to talk for 20 minutes")).toBeTruthy());
  const items = within(updates).getAllByRole("listitem").map((item) => item.textContent ?? "");
  expect(items[0]).toContain("Meera would like to talk for 20 minutes");
  expect(items.at(-1)).toContain("Nana sent you a voice note");
});

test("something another page sent you here to ask is put in the chat once", async () => {
  open({ pathname: "/", state: { draft: "I want to talk to Meera this week" } });
  const box = (await screen.findByLabelText("Your message")) as HTMLInputElement;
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
  const box = (await screen.findByLabelText("Your message")) as HTMLInputElement;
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

test("updates say when 'Did you two talk?' is waiting, and stop once it is answered", async () => {
  messages = [agent("a1", TALKED(null))];
  open();
  expect(await screen.findByText("Did you and Meera talk? Tell your agent in the chat.")).toBeTruthy();
  cleanup();
  messages = [agent("a1", TALKED(null)), agent("a2", TALKED("yes"))];
  open();
  const updates = (await screen.findByRole("heading", { name: /^Updates/ })).closest("section") as HTMLElement;
  expect(within(updates).queryByText(/Tell your agent in the chat/)).toBeNull();
});

test("updates say when a weekly call is up again this week", async () => {
  messages = [
    agent("a1", {
      kind: "plan", nickname: "Dadi", has_app: true, minutes: 20, options: [], words_to_send: null,
      voice_url: null, voice_ms: null, voice_words: null, is_again_this_week: true, repeats: "weekly",
    }),
  ];
  open();
  expect(await screen.findByText("Your weekly call with Dadi is up again this week")).toBeTruthy();
});

test("a reminder that repeats says how often", async () => {
  messages = [agent("a1", { kind: "reminders", reminders: [{ reminder_id: "r1", what: "buy milk", at: SUNDAY, state: "pending", repeats: "weekly" }] })];
  open();
  const heading = await screen.findByRole("heading", { name: "Reminders" });
  const section = within(heading.closest("section") as HTMLElement);
  await waitFor(() => expect(section.getByText(/^Every Sunday/)).toBeTruthy());
});

test("memories the agent really keeps come first, can be forgotten, and the placeholders still follow", async () => {
  messages = [
    agent("a1", { kind: "memory", memory: { memory_id: "k1", nickname: "Riya", words: "Riya prefers evenings" }, is_used_for_times: true, reminds_at: null, is_changed: false }),
  ];
  open("/memories");
  const book = await screen.findByRole("region", { name: "Because the little things matter." });
  const pages = within(book).getAllByRole("listitem");
  expect(pages[0]?.getAttribute("aria-label")).toBe("Riya");
  // The invented ones are still there, after it.
  expect(within(book).getByRole("listitem", { name: "Kabir" })).toBeTruthy();
  await userEvent.click(screen.getByRole("button", { name: "Forget this: Riya prefers evenings" }));
  await waitFor(() => expect(calls).toContain("DELETE /v1/memories/k1"));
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
    expect(screen.getByText("Nobody has shared their free times yet.")).toBeTruthy();
    expect(screen.queryByRole("heading", { name: "Notes" })).toBeNull();
    cleanup();

    open("/explore");
    expect(await screen.findByText(/When someone suggests a book or a film/)).toBeTruthy();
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
    messages = [
      agent("a1", { kind: "memory", memory: { memory_id: "k1", nickname: "Riya", words: "Riya prefers evenings" }, is_used_for_times: false, reminds_at: null, is_changed: false }),
    ];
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
        reminders={[{ id: "r1", title: "Call Nana", at: "2026-12-28T13:30:00Z", repeats: null }]}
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
