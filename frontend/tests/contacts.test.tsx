import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, expect, test, vi } from "vitest";
import { ImportContacts } from "../src/features/circle/ImportContacts";
import { PeopleBook } from "../src/features/home/PeopleBook";
import { WordsProvider, wordsFor } from "../src/voice/words";
import { json } from "./media";

const LIST = {
  contacts: [
    { id: "c1", name: "Bua", phone: null },
    { id: "c2", name: "Chachi", phone: "12" },
    { id: "c3", name: "Nani", phone: "+919876543210" },
  ],
};

let sent: { method: string; path: string; body: unknown }[];
let list: typeof LIST;
const go = vi.fn();

beforeEach(() => {
  sent = [];
  list = LIST;
  go.mockReset();
  vi.stubGlobal("location", { ...window.location, assign: go });
  vi.stubGlobal("fetch", async (path: string, init?: RequestInit) => {
    const method = init?.method ?? "GET";
    const body = init?.body ? JSON.parse(init.body as string) : null;
    sent.push({ method, path, body });
    if (path === "/v1/contacts/connect") return json({ url: "https://accounts.google.com/o/oauth2/v2/auth?x" });
    if (path === "/v1/contacts" && method === "GET") return json(list);
    if (path === "/v1/contacts/add") {
      return json({
        added: [{ id: "p1", nickname: "Bua" }, { id: "p2", nickname: "Nani" }],
        skipped: [{ name: "Chachi", why: "Write the number with its country code, such as +91 98765 43210." }],
      });
    }
    return new Response(null, { status: 204 });
  });
});

const book = () =>
  render(
    <MemoryRouter>
      <WordsProvider value={wordsFor("en")}>
        <PeopleBook
          name="Om"
          friends={[{ id: "p9", name: "bonda", nextCall: null, hasApp: false, canEdit: true }]}
          onSchedule={() => {}}
          onRemind={() => {}}
        />
      </WordsProvider>
    </MemoryRouter>,
  );

const page = (status: string) =>
  render(
    <MemoryRouter initialEntries={[`/people/import?contacts=${status}`]}>
      <WordsProvider value={wordsFor("en")}>
        <Routes>
          <Route path="/people/import" element={<ImportContacts />} />
          <Route path="/" element={<p>Home</p>} />
        </Routes>
      </WordsProvider>
    </MemoryRouter>,
  );

test("adding people has its own place, apart from calling someone", () => {
  book();
  const adding = screen.getByRole("group", { name: "Add to your people" });
  expect(within(adding).getByRole("link", { name: "Add someone" }).getAttribute("href")).toBe("/people/new");
  expect(within(adding).getByRole("button", { name: "Import from Google Contacts" })).toBeTruthy();
  const calling = screen.getByRole("button", { name: "Schedule a call" }).parentElement!;
  expect(within(calling).queryByRole("button", { name: "Import from Google Contacts" })).toBeNull();
});

test("importing goes to Google to ask for your contacts", async () => {
  book();
  await userEvent.click(screen.getByRole("button", { name: "Import from Google Contacts" }));
  await waitFor(() => expect(go).toHaveBeenCalledWith("https://accounts.google.com/o/oauth2/v2/auth?x"));
  expect(sent[0]).toMatchObject({ method: "POST", path: "/v1/contacts/connect" });
});

test("you tick who to add, and only they are added", async () => {
  page("ready");
  const add = await screen.findByRole("button", { name: "Add 0 people" });
  expect((add as HTMLButtonElement).disabled).toBe(true);
  await userEvent.click(screen.getByRole("checkbox", { name: /Nani/ }));
  await userEvent.click(screen.getByRole("checkbox", { name: /Bua/ }));
  await userEvent.click(screen.getByRole("checkbox", { name: /Chachi/ }));
  await userEvent.click(screen.getByRole("button", { name: "Add 3 people" }));
  await waitFor(() => expect(sent.at(-1)?.path).toBe("/v1/contacts/add"));
  expect(sent.at(-1)?.body).toEqual({ ids: ["c3", "c1", "c2"], language: "en-IN" });
  expect(await screen.findByText("Added Bua and Nani.")).toBeTruthy();
  expect(screen.getByText(/Chachi: Write the number with its country code/)).toBeTruthy();
  expect(screen.getByRole("link", { name: "Back to your people" }).getAttribute("href")).toBe("/");
});

test("a long list can be searched", async () => {
  page("ready");
  await userEvent.type(await screen.findByRole("searchbox", { name: "Find someone" }), "na");
  expect(screen.getByRole("checkbox", { name: /Nani/ })).toBeTruthy();
  expect(screen.queryByRole("checkbox", { name: /Bua/ })).toBeNull();
});

test("an unticked permission says what to do, and can be tried again", async () => {
  page("incomplete");
  expect(await screen.findByText(/tick the box for your contacts/)).toBeTruthy();
  await userEvent.click(screen.getByRole("button", { name: "Try again" }));
  await waitFor(() => expect(go).toHaveBeenCalled());
});

test("once the list has gone, it offers to read it again", async () => {
  list = { contacts: [] };
  page("ready");
  expect(await screen.findByText(/The list from Google is kept for ten minutes/)).toBeTruthy();
  expect(screen.getByRole("button", { name: "Import from Google Contacts" })).toBeTruthy();
});
