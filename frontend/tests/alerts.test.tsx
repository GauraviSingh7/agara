import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, expect, test, vi } from "vitest";
import { AppNav } from "../src/ui/AppNav";
import { WordsProvider, wordsFor } from "../src/voice/words";
import { json } from "./media";

const LINKED = {
  id: "a1", kind: "linked", nickname: "Om", person_id: "p1", title: null,
  created_at: new Date().toISOString(), is_read: false,
};
const BOARD = { ...LINKED, id: "a2", kind: "board", title: "Dune" };

let found: unknown;
let posts: string[];

beforeEach(() => {
  found = { unread: 2, items: [BOARD, LINKED] };
  posts = [];
  vi.stubGlobal("fetch", async (path: string, init: RequestInit = {}) => {
    if ((init.method ?? "GET") !== "GET") {
      posts.push(path);
      return new Response(null, { status: 204 });
    }
    if (path === "/v1/alerts") return found instanceof Error ? Promise.reject(found) : json(found);
    return json([]);
  });
});

function nav(language = "en") {
  render(
    <MemoryRouter>
      <WordsProvider value={wordsFor(language)}>
        <AppNav />
      </WordsProvider>
    </MemoryRouter>,
  );
}

test("the bell says how many are new, and opening it reads them", async () => {
  nav();
  const bell = await screen.findByRole("button", { name: "Notifications, 2 new" });
  expect(screen.getByText("2")).toBeTruthy();
  await userEvent.click(bell);
  expect(screen.getByText("Om added “Dune” to their board ✨")).toBeTruthy();
  expect(screen.getByText("Om accepted your invite. You're connected 💙")).toBeTruthy();
  await waitFor(() => expect(posts).toEqual(["/v1/alerts/read"]));
  expect(screen.getByRole("button", { name: "Notifications" })).toBeTruthy();
  expect(screen.queryByText("2")).toBeNull();
});

test("a look that began before the bell was opened does not bring the count back", async () => {
  nav();
  const bell = await screen.findByRole("button", { name: "Notifications, 2 new" });
  // The window gets focus as the bell is pressed, and that look answers only afterwards.
  let answer: (response: Response) => void = () => undefined;
  const late = new Promise<Response>((resolve) => (answer = resolve));
  const before = globalThis.fetch;
  vi.stubGlobal("fetch", (path: string, init?: RequestInit) =>
    path === "/v1/alerts" && !init?.method ? late : before(path, init),
  );
  window.dispatchEvent(new Event("focus"));
  await userEvent.click(bell);
  answer(json({ unread: 2, items: [BOARD, LINKED] }));
  await waitFor(() => expect(posts).toEqual(["/v1/alerts/read"]));
  await new Promise((resolve) => setTimeout(resolve, 20));
  expect(screen.getByRole("button", { name: "Notifications" })).toBeTruthy();
  expect(screen.getAllByText("just now")).toHaveLength(2);
});

test("with nothing new there is no count, and nothing to read", async () => {
  found = { unread: 0, items: [{ ...LINKED, is_read: true }] };
  nav();
  await userEvent.click(await screen.findByRole("button", { name: "Notifications" }));
  expect(await screen.findByText(/Om accepted your invite/)).toBeTruthy();
  expect(posts).toEqual([]);
});

test("an empty bell says so", async () => {
  found = { unread: 0, items: [] };
  nav();
  await userEvent.click(await screen.findByRole("button", { name: "Notifications" }));
  expect(screen.getByText("Nothing new yet.")).toBeTruthy();
});

test("in Hindi", async () => {
  nav("hi-IN");
  await userEvent.click(await screen.findByRole("button", { name: "सूचनाएँ, 2 नई" }));
  expect(screen.getByText("Om ने आपका न्योता मान लिया। अब आप जुड़ गए हैं 💙")).toBeTruthy();
  expect(screen.getByText("Om ने अपने बोर्ड पर “Dune” जोड़ा ✨")).toBeTruthy();
});

test("when the bell can't be reached, the bar still works", async () => {
  found = new Error("offline");
  nav();
  expect(await screen.findByRole("button", { name: "Notifications" })).toBeTruthy();
  expect(screen.getByRole("link", { name: "agara" })).toBeTruthy();
});

test.each([
  ["reply", "Om replied to your note."],
  ["agreed", "Om said yes to your plan."],
  ["moved", "Om changed your plan."],
  ["cancelled", "Om cancelled your plan."],
  ["talked", "Did you and Om talk?"],
  ["weekly", "Your weekly call with Om is coming up."],
])("the %s line opens the home chat", async (kind, text) => {
  found = { unread: 1, items: [{ ...LINKED, kind }] };
  nav();
  await userEvent.click(await screen.findByRole("button", { name: "Notifications, 1 new" }));
  expect(screen.getByText(text).closest("a")?.getAttribute("href")).toBe("/");
});

test("a line from the chat opens the chat at its card", async () => {
  const talked = { ...LINKED, id: "a3", kind: "talked", message_id: "m1" };
  found = { unread: 1, items: [talked, { ...BOARD, message_id: null }] };
  nav();
  await userEvent.click(await screen.findByRole("button", { name: "Notifications, 1 new" }));
  expect(screen.getByRole("link", { name: /Did you and Om talk/ }).getAttribute("href")).toBe("/?message=m1");
  expect(screen.getByRole("link", { name: /added “Dune”/ }).getAttribute("href")).toBe("/board");
});
