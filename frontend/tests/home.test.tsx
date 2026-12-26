import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, expect, test, vi } from "vitest";
import { Archive } from "../src/features/home/Archive";
import { Coverflow } from "../src/features/home/Coverflow";
import type { Recommendation } from "../src/features/home/data";
import { Home } from "../src/features/home/Home";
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

beforeEach(() => {
  home = { people: PEOPLE, next_call: CALL, reminders: REMINDERS };
  calls = [];
  isDown = false;
  vi.stubGlobal("fetch", async (path: string, init?: RequestInit) => {
    calls.push(`${init?.method ?? "GET"} ${path}`);
    if (path === "/v1/home") return isDown ? json({ detail: "down" }, 500) : json(home);
    if (path === "/v1/reminders/r1/done") {
      home = { ...home, reminders: REMINDERS.slice(1) };
      return new Response(null, { status: isDown ? 500 : 204 });
    }
    return json([]);
  });
});

function open() {
  render(
    <MemoryRouter>
      <WordsProvider value={wordsFor("en")}>
        <Home name="Om" agentName="Mitra" />
      </WordsProvider>
    </MemoryRouter>,
  );
}

test("greets you, and shows the people your agent knows", async () => {
  open();
  expect(await screen.findByRole("heading", { name: "Who would you like to talk to?" })).toBeTruthy();
  const people = within(screen.getByRole("radiogroup", { name: "Your people" }));
  expect(people.getAllByRole("radio").map((tag) => tag.textContent)).toEqual(["Riya", "Dadi", "Nana"]);
});

test("choosing someone puts them in focus, and scheduling asks the agent in the chat", async () => {
  open();
  await userEvent.click(await screen.findByRole("radio", { name: "Riya" }));
  expect(screen.getByRole("radio", { name: "Riya" }).getAttribute("aria-checked")).toBe("true");
  expect(screen.getByText(/^Call on Sunday/)).toBeTruthy();

  await userEvent.click(screen.getByRole("button", { name: "Schedule a call" }));
  const box = screen.getByLabelText("Your message") as HTMLInputElement;
  expect(box.value).toBe("I want to talk to Riya this week");
  expect(document.activeElement).toBe(box);
});

test("the arrow keys move along the people", async () => {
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

test("nothing is made up for someone with nobody in the app yet", async () => {
  home = { people: [], next_call: null, reminders: [] };
  open();
  expect(await screen.findByText(/You haven't added anyone yet/)).toBeTruthy();
  expect(screen.getByText("No call is planned. Ask your agent to find a time.")).toBeTruthy();
  for (const title of ["Something to talk about", "Worth remembering", "Notes"]) {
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

test("opening a file shows its note", async () => {
  const files = ["Dadi", "Kabir"].map((label) => ({ id: label, label, text: `About ${label}` }));
  render(
    <WordsProvider value={wordsFor("en")}>
      <Archive files={files} />
    </WordsProvider>,
  );
  await userEvent.click(screen.getByRole("button", { name: "Open Kabir" }));
  expect(screen.getByText("Note 2 / 2")).toBeTruthy();
  expect(screen.getByText("About Kabir", { selector: ".sr-only" })).toBeTruthy();
});
