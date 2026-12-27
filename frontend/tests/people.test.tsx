import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes, useLocation } from "react-router-dom";
import { beforeEach, expect, test, vi } from "vitest";
import { AddPersonLink } from "../src/features/circle/AddPersonLink";
import { PersonPage } from "../src/features/circle/PersonPage";
import { WordsProvider, wordsFor } from "../src/voice/words";
import { json } from "./media";

const MAUSI = {
  id: "p1",
  nickname: "Mausi",
  language: "hi-IN",
  gender: "Female",
  phone: "+919876543210",
  has_whatsapp: false,
  rhythm: "monthly",
};

let sent: { method: string; path: string; body: unknown }[];
let refusal: string | null;

beforeEach(() => {
  sent = [];
  refusal = null;
  vi.stubGlobal("fetch", async (path: string, init?: RequestInit) => {
    const method = init?.method ?? "GET";
    if (method === "GET") return json([MAUSI]);
    const body = init?.body ? JSON.parse(init.body as string) : null;
    sent.push({ method, path, body });
    if (refusal) return json({ detail: refusal }, 422);
    return method === "DELETE" ? new Response(null, { status: 204 }) : json({ id: "p2", ...body });
  });
});

function HomeStandIn() {
  const { state } = useLocation();
  return <p>Home: {(state as { draft?: string } | null)?.draft ?? "nothing to say"}</p>;
}

function open(entry: string, language = "en") {
  render(
    <MemoryRouter initialEntries={[entry]}>
      <WordsProvider value={wordsFor(language)}>
        <Routes>
          <Route path="/" element={<HomeStandIn />} />
          <Route path="/chat" element={<AddPersonLink name="Bua & co" />} />
          <Route path="/people/new" element={<PersonPage />} />
          <Route path="/people/:id" element={<PersonPage />} />
        </Routes>
      </WordsProvider>
    </MemoryRouter>,
  );
}

test("adding someone needs only a name, and the chat is then ready to ask for a call", async () => {
  open("/people/new");
  await userEvent.type(screen.getByLabelText(/What do you call them/), "Dadi");
  await userEvent.selectOptions(screen.getByLabelText(/Their language/), "hi-IN");
  await userEvent.click(screen.getByRole("button", { name: "Add them" }));

  expect(await screen.findByText("Home: I want to talk to Dadi this week")).toBeTruthy();
  expect(sent).toEqual([
    {
      method: "POST",
      path: "/v1/people",
      body: { nickname: "Dadi", language: "hi-IN", gender: null, phone: null, has_whatsapp: true, rhythm: "weekly" },
    },
  ]);
});

test("a name from the chat is filled in", async () => {
  open("/chat");
  await userEvent.click(screen.getByRole("link", { name: "Add Bua & co" }));
  expect(screen.getByLabelText(/What do you call them/)).toHaveProperty("value", "Bua & co");
});

test("a refusal is shown, and nothing typed is lost", async () => {
  refusal = "Write the number with its country code, such as +91 98765 43210.";
  open("/people/new?name=Dadi");
  await userEvent.type(screen.getByLabelText(/Their phone number/), "98765");
  await userEvent.click(screen.getByRole("button", { name: "Add them" }));
  expect((await screen.findByRole("alert")).textContent).toBe(refusal);
  expect(screen.getByLabelText(/Their phone number/)).toHaveProperty("value", "98765");
  expect(screen.getByRole("button", { name: "Add them" })).toHaveProperty("disabled", false);
});

test("someone can be changed", async () => {
  open("/people/p1");
  const name = await screen.findByLabelText(/What do you call them/);
  expect(name).toHaveProperty("value", "Mausi");
  await userEvent.selectOptions(screen.getByLabelText(/How often/), "daily");
  await userEvent.click(screen.getByRole("button", { name: "Save" }));
  expect(await screen.findByText("Home: nothing to say")).toBeTruthy();
  expect(sent[0]).toMatchObject({ method: "PUT", path: "/v1/people/p1", body: { rhythm: "daily", has_whatsapp: false } });
});

test("someone is only removed after a second yes", async () => {
  open("/people/p1");
  await userEvent.click(await screen.findByRole("button", { name: "Remove Mausi" }));
  expect(sent).toEqual([]);
  await userEvent.click(screen.getByRole("button", { name: "Yes, remove" }));
  expect(await screen.findByText(/^Home/)).toBeTruthy();
  expect(sent).toMatchObject([{ method: "DELETE", path: "/v1/people/p1" }]);
});

test("a person who is not there says so", async () => {
  open("/people/other");
  expect((await screen.findByRole("alert")).textContent).toBe("We can't find that person.");
});

test("the form is in Hindi too, and starts with Hindi", () => {
  open("/people/new", "hi");
  expect(screen.getByRole("heading", { name: "किसी को जोड़ें" })).toBeTruthy();
  expect(screen.getByLabelText(/उनकी भाषा/)).toHaveProperty("value", "hi-IN");
});
