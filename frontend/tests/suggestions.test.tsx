import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, expect, test, vi } from "vitest";
import type { Card, Message, PlanCard } from "../src/features/chat/api";
import { ChatScreen } from "../src/features/chat/ChatScreen";
import type { SuggestionsCard } from "../src/features/suggestions/api";
import { TastesSection } from "../src/features/suggestions/TastesSection";
import { flush } from "../src/voice/outbox";
import { WordsProvider, wordsFor } from "../src/voice/words";
import { json } from "./media";

const SUNDAY = "2026-12-27T13:30:00Z";
const MONDAY = "2026-12-28T13:30:00Z";

const place = (id: string, name: string, kind: "cafe" | "park_walk" | "meal") => ({
  place_id: id,
  name,
  area: "Indiranagar",
  kind,
  reasons: ["YOU_LIKE_KIND" as const, "QUIET" as const, "TIME_FITS" as const],
  map_url: `https://maps.example/${id}`,
  source_url: `https://lbb.example/${id}`,
  source: "lbb.example",
  hours_listed: "9 AM - 9 PM" as string | null,
  check_first: false,
});

const suggestions = (changes: Partial<SuggestionsCard> = {}): SuggestionsCard => ({
  kind: "suggestions",
  set_id: "s1",
  nickname: "Riya",
  mine: true,
  state: "made",
  cards: [place("a", "Third Wave", "cafe"), place("b", "Lalbagh", "park_walk"), place("c", "MTR", "meal")],
  times: [],
  agreed: null,
  place_name: null,
  chosen_start: null,
  asks_tastes: false,
  ...changes,
});

const theirs = (changes: Partial<SuggestionsCard> = {}) =>
  suggestions({
    mine: false,
    state: "sent",
    times: [
      { start: SUNDAY, place_ids: ["a"] },
      { start: MONDAY, place_ids: ["a", "b", "c"] },
    ],
    ...changes,
  });

const agent = (card: unknown): Message => ({
  id: "a1",
  author: "agent",
  words: null,
  voice_url: null,
  duration_ms: null,
  card: card as Card,
  created_at: "2026-12-26T10:00:00Z",
});

let card: unknown;
let posts: { path: string; method: string; body: unknown }[];
let tastes: object;

beforeEach(async () => {
  posts = [];
  tastes = { set: false, favourites: [], crossed: null, needs: [], price_ceiling: 3, home_area: null, city: null };
  vi.stubGlobal("fetch", async (path: string, init?: RequestInit) => {
    const method = init?.method ?? "GET";
    if (method !== "GET") {
      posts.push({ path, method, body: JSON.parse(String(init?.body ?? "null")) });
      return json(path === "/v1/tastes" ? tastes : agent(null));
    }
    if (path === "/v1/chat/messages") return json([agent(card)]);
    if (path === "/v1/tastes") return json(tastes);
    return json([]);
  });
  await flush("/v1/chat/messages");
  posts = [];
});

async function show(shown: unknown, language = "en") {
  card = shown;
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

const button = (name: string | RegExp) => screen.getByRole("button", { name });
const posted = () => waitFor(() => expect(posts.length).toBe(1)).then(() => posts[0]!);

const plan: PlanCard = {
  kind: "plan",
  nickname: "Riya",
  has_app: true,
  minutes: 60,
  options: [SUNDAY],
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
  way: "in_person",
  place: { kind: "open", words: null, map_url: null },
  can_suggest: true,
  needs_area: false,
  places: null,
};

test("a plan with the place open can ask for one, and only then", async () => {
  await show(plan);
  fireEvent.click(button("Find us a place"));
  expect((await posted()).path).toBe("/v1/chat/messages/a1/suggest");
});

test("no button where the server can't suggest", async () => {
  await show({ ...plan, can_suggest: false });
  expect(screen.queryByRole("button", { name: "Find us a place" })).toBeNull();
});

const fill = (label: string, value: string) =>
  fireEvent.change(screen.getByLabelText(label), { target: { value } });

test("with no area yet it asks for one, saves it, then searches", async () => {
  await show({ ...plan, needs_area: true });
  fireEvent.click(button("Find us a place"));
  expect(screen.getByText("Which area are you usually in?")).toBeTruthy();
  expect(screen.getByText(/The other person never sees it/)).toBeTruthy();
  fireEvent.click(button("Find places"));
  expect(posts).toEqual([]);
  fill("Area", " Indiranagar ");
  fill("City", "Bengaluru");
  fireEvent.click(button("Find places"));
  await waitFor(() => expect(posts).toHaveLength(2));
  expect(posts).toMatchObject([
    {
      path: "/v1/tastes/area",
      method: "PATCH",
      body: { home_area: "Indiranagar", city: "Bengaluru" },
    },
    { path: "/v1/chat/messages/a1/suggest", method: "POST" },
  ]);
});

test.each([
  ["इंदिरानगर", true],
  ["HSR Layout, Sector-2.", true],
  ["<b>here</b>", false],
  ["   ", false],
])("an area typed as %j", async (typed, isTaken) => {
  await show({ ...plan, needs_area: true });
  fireEvent.click(button("Find us a place"));
  fill("Area", typed);
  expect((screen.getByLabelText("Area") as HTMLInputElement).validity.valid).toBe(isTaken);
});

test("while it looks, the rest of the card works, and the answer arrives by itself", async () => {
  vi.useFakeTimers({ shouldAdvanceTime: true });
  await show({ ...plan, places: "looking" });
  const looking = screen.getByText("Looking for places. This takes up to a minute.");
  expect(looking.getAttribute("role")).toBe("status");
  expect(screen.queryByRole("button", { name: "Find us a place" })).toBeNull();
  expect(button("Yes, ask Riya")).toHaveProperty("disabled", false);
  // The same message changes, and no new one arrives to say so.
  card = suggestions();
  await act(() => vi.advanceTimersByTimeAsync(4100));
  expect(await screen.findByText("Places for you and Riya")).toBeTruthy();
  vi.useRealTimers();
});

test("a search that found nothing says so", async () => {
  await show({ ...plan, places: "none" });
  expect(screen.getByText(/I found nothing I'm sure of/).getAttribute("role")).toBe("status");
  expect(button("Look again")).toBeTruthy();
});

test("nothing more to try once the day's searches are used up", async () => {
  await show({ ...plan, places: "none", can_suggest: false });
  expect(screen.getByText(/I found nothing I'm sure of/)).toBeTruthy();
  expect(screen.queryByRole("button", { name: "Look again" })).toBeNull();
});

test("each place says where it is, when it is listed as open and where that was seen", async () => {
  const unsure = {
    ...place("b", "<img src=x>", "park_walk"),
    hours_listed: null,
    check_first: true,
    source_url: "javascript:alert(1)",
  };
  const shown = await show(suggestions({ cards: [place("a", "Third Wave", "cafe"), unsure] }));
  expect(within(shown).getByText("Café · Indiranagar")).toBeTruthy();
  expect(within(shown).getByText("Listed as open: 9 AM - 9 PM")).toBeTruthy();
  expect(within(shown).getAllByText("Check that it's open before you go.")).toHaveLength(1);
  const source = within(shown).getByRole("link", { name: "Seen on lbb.example: Third Wave" });
  expect(source.getAttribute("href")).toBe("https://lbb.example/a");
  expect(source.getAttribute("rel")).toBe("noreferrer nofollow");
  expect(source.getAttribute("target")).toBe("_blank");
  // Only a secure page is linked, and what the web says stays text.
  expect(within(shown).queryByRole("link", { name: /Seen on .*img/ })).toBeNull();
  expect(within(shown).getByText("<img src=x>")).toBeTruthy();
  expect(shown.querySelector("img")).toBeNull();
});

test("the asker sees three places, two reasons each, a map and who found them", async () => {
  const shown = await show(suggestions());
  expect(within(shown).getAllByRole("listitem")).toHaveLength(3);
  expect(within(shown).getByText("You said you like cafés.")).toBeTruthy();
  expect(within(shown).queryByText("It fits the time you are both free.")).toBeNull();
  expect(within(shown).getByRole("link", { name: "Open in Maps: Lalbagh" })).toBeTruthy();
  expect(within(shown).getByText("Found on the web by Sarvam AI. Check before you go.")).toBeTruthy();
  fireEvent.click(button("Why not another place?"));
  expect(screen.getByText("It wasn't one of the best fits for this plan.")).toBeTruthy();
  expect(posts).toEqual([]);
});

test("one place can be crossed out, brought back, and another chosen", async () => {
  await show(suggestions());
  fireEvent.click(button("Cross out Lalbagh"));
  expect(screen.getByText("Lalbagh is crossed out.")).toBeTruthy();
  fireEvent.click(button("Bring back Lalbagh"));
  expect(screen.getByText("Nothing is crossed out.")).toBeTruthy();
  fireEvent.click(button("Cross out Lalbagh"));
  fireEvent.click(button("Cross out MTR"));
  expect(button("Cross out Lalbagh")).toBeTruthy();
  fireEvent.click(button("Ask Riya"));
  expect(await posted()).toMatchObject({ path: "/v1/suggestions/s1/send", body: { cross_out: "c" } });
});

test("two places leave nothing to cross out", async () => {
  await show(suggestions({ cards: [place("a", "Third Wave", "cafe"), place("b", "Lalbagh", "park_walk")] }));
  expect(screen.queryByRole("button", { name: /Cross out/ })).toBeNull();
});

test("or just call turns the plan into a call", async () => {
  await show(suggestions());
  fireEvent.click(button("Or just call."));
  expect(await posted()).toMatchObject({
    path: "/v1/chat/messages/a1/yes",
    body: { words: null, as_call: true },
  });
});

test("the other person picks a place, then a time that suits it, then says yes", async () => {
  await show(theirs());
  expect(button("Yes, let's meet")).toHaveProperty("disabled", true);
  expect(screen.queryByText("Which time?")).toBeNull();
  fireEvent.click(screen.getByRole("radio", { name: /Third Wave/ }));
  fireEvent.click(screen.getByRole("radio", { name: /27 December/ }));
  // That time is not one for the park, so it has to be chosen again.
  fireEvent.click(screen.getByRole("radio", { name: /Lalbagh/ }));
  expect(screen.queryByRole("radio", { name: /27 December/ })).toBeNull();
  expect(button("Yes, let's meet")).toHaveProperty("disabled", true);
  fireEvent.click(screen.getByRole("radio", { name: /28 December/ }));
  expect(posts).toEqual([]);
  fireEvent.click(button("Yes, let's meet"));
  expect(await posted()).toMatchObject({
    path: "/v1/suggestions/s1/pick",
    body: { place_id: "b", start: MONDAY },
  });
});

test.each([
  ["None of these", "none_of_these"],
  ["Not now", "not_now"],
])("%s", async (name, answer) => {
  await show(theirs());
  fireEvent.click(button(name));
  expect(await posted()).toMatchObject({
    path: "/v1/suggestions/s1/refuse",
    body: { answer, place_id: null },
  });
});

test("not this kind asks which kind", async () => {
  await show(theirs());
  fireEvent.click(button("Not this kind"));
  fireEvent.click(button("A walk in a park"));
  expect(await posted()).toMatchObject({ body: { answer: "not_this_kind", place_id: "b" } });
});

test.each([
  [{ state: "sent" as const }, "Riya has your suggestions"],
  [{ state: "answered" as const, agreed: false }, "Riya said no"],
  [{ state: "expired" as const }, "These suggestions have passed"],
  [
    { state: "answered" as const, agreed: true, place_name: "MTR", chosen_start: SUNDAY },
    "You and Riya will meet",
  ],
])("later state %j", async (changes, title) => {
  await show(suggestions(changes));
  expect(screen.getByText(title)).toBeTruthy();
  expect(screen.queryByRole("button", { name: /Ask Riya|Cross out/ })).toBeNull();
});

test("tastes are offered gently, and only when not set", async () => {
  await show(suggestions({ asks_tastes: true }));
  expect(screen.getByRole("link", { name: /Tell me what you like/ })).toHaveProperty(
    "href",
    expect.stringContaining("/settings#tastes"),
  );
});

test("Hindi", async () => {
  await show(theirs(), "hi");
  expect(screen.getByText("कौन सी जगह?")).toBeTruthy();
  expect(button("इनमें से कोई नहीं")).toBeTruthy();
});

test("a nearby match only fills the message box", async () => {
  await show({ kind: "nearby", nickname: "Riya", person_id: "p1" });
  expect(screen.getByText("You and Riya are both up for a plan.")).toBeTruthy();
  fireEvent.click(button("Plan something"));
  expect(screen.getByLabelText("Your message")).toHaveProperty("value", "I want to meet Riya");
  expect(posts).toEqual([]);
});

test("the one who sent an invite is told when it links them", async () => {
  await show({ kind: "linked", nickname: "Riya", person_id: "p1" });
  expect(screen.getByText("Riya answered your invite. You two are linked now.")).toBeTruthy();
});

test("tastes: two to enjoy, one crossed out, needs, price and area are saved", async () => {
  render(<TastesSection />);
  await screen.findByText("What you like");
  expect(screen.getByText(/Nobody else sees this/)).toBeTruthy();
  expect(screen.getByText(/may hint at your part of the city/)).toBeTruthy();
  fireEvent.click(button("Enjoy: Café"));
  fireEvent.click(button("Enjoy: Film"));
  expect(button("Enjoy: Market")).toHaveProperty("disabled", true);
  // Crossing out a favourite takes it off the favourites.
  fireEvent.click(button("Cross out: Film"));
  fireEvent.click(button("Cross out: Market"));
  fireEvent.click(screen.getByLabelText("Vegetarian food"));
  fireEvent.change(screen.getByLabelText("Price for one person"), { target: { value: "1" } });
  // One without the other finds nothing, so both are asked for.
  fill("Area", "Indiranagar");
  fireEvent.click(button("Save what I like"));
  expect(posts).toEqual([]);
  fill("City", "Bengaluru");
  fireEvent.click(button("Save what I like"));
  await screen.findByText("Saved.");
  expect(posts[0]).toEqual({
    path: "/v1/tastes",
    method: "PUT",
    body: {
      favourites: ["cafe"],
      crossed: "market",
      needs: ["veg"],
      price_ceiling: 1,
      home_area: "Indiranagar",
      city: "Bengaluru",
    },
  });
});

test("tastes: the area can be cleared, and nothing else is saved with it", async () => {
  tastes = { ...tastes, home_area: "Indiranagar", city: "Bengaluru" };
  render(<TastesSection />);
  await screen.findByText("What you like");
  fireEvent.click(button("Clear my area"));
  await screen.findByText("Cleared.");
  expect(posts).toEqual([
    { path: "/v1/tastes/area", method: "PATCH", body: { home_area: null, city: null } },
  ]);
  expect(screen.getByLabelText("Area")).toHaveProperty("value", "");
  expect(screen.queryByRole("button", { name: "Clear my area" })).toBeNull();
});
