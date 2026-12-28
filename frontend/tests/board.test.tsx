import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes, useLocation } from "react-router-dom";
import { beforeEach, expect, test, vi } from "vitest";
import type { About, Board, Item } from "../src/features/board/api";
import { BoardPage } from "../src/features/board/BoardPage";
import { findCovers, forgetCovers } from "../src/features/board/covers";
import { guessFrom, pastedLink, whereToLook } from "../src/features/board/links";
import { ExplorePage } from "../src/features/home/ExplorePage";
import { WordsProvider, wordsFor } from "../src/voice/words";
import { json } from "./media";

const PIKU: Item = {
  id: "i1", kind: "film", title: "Piku", byline: null, year: null, picture: null, link: null,
  is_private: false, state: "want", rating: null, review: null,
};
const RIYA = { person_id: "p1", nickname: "Riya" };
const POSTER = "https://upload.wikimedia.org/wikipedia/en/9/98/Piku.jpg";
const FOUND: About = { title: "Piku", byline: "Shoojit Sarcar", year: 2015, picture: POSTER };

const asPage = ({ title, byline, year, picture }: About, index: number) => ({
  title, index, description: `${year} film by ${byline}`, thumbnail: { source: `${picture}?utm_source=x` },
});

let board: Board;
let covers: About[];
let isBusyThere: boolean;
let sent: { method: string; path: string; body: unknown }[];
let refusal: string | null;

beforeEach(() => {
  board = { items: [], shared: [], linked: [RIYA] };
  covers = [];
  isBusyThere = false;
  sent = [];
  refusal = null;
  forgetCovers();
  vi.stubGlobal("fetch", async (path: string, init: RequestInit = {}) => {
    const method = init.method ?? "GET";
    if (path.startsWith("https://en.wikipedia.org/")) {
      return isBusyThere ? json({}, 429) : json({ query: { pages: covers.map(asPage) } });
    }
    if (path.startsWith("https://openlibrary.org/")) return json({ docs: [] });
    if (path === "/v1/board" && method === "GET") return json(board);
    if (path === "/v1/home") return json({ people: [], next_call: null, reminders: [] });
    if (method === "GET") return json([]);
    sent.push({ method, path, body: init.body ? JSON.parse(String(init.body)) : null });
    if (refusal) return json({ detail: refusal }, 422);
    return method === "POST" ? json({ ...PIKU, ...(JSON.parse(String(init.body)) as Item) }, 201) : new Response(null, { status: 204 });
  });
});

const Chat = () => <p>chat: {(useLocation().state as { draft: string }).draft}</p>;

function open(path = "/board", language = "en-IN") {
  render(
    <WordsProvider value={wordsFor(language)}>
      <MemoryRouter initialEntries={[path]}>
        <Routes>
          <Route path="/board" element={<BoardPage />} />
          <Route path="/explore" element={<ExplorePage />} />
          <Route path="/" element={<Chat />} />
        </Routes>
      </MemoryRouter>
    </WordsProvider>,
  );
}

const nameBox = () => screen.getByLabelText(/Name or link/);
const add = () => userEvent.click(screen.getByRole("button", { name: "Add to your board" }));

test("something already watched goes to Done, and its review is asked for at once", async () => {
  open();
  await userEvent.type(nameBox(), "Piku");
  await userEvent.click(await screen.findByRole("button", { name: "I’ve watched it" }));
  board.items = [{ ...PIKU, state: "done", me_too: [] }];
  await add();
  expect(await screen.findByRole("button", { name: "Done (1)", pressed: true })).toBeTruthy();
  expect(screen.getByRole("button", { name: "4 stars" })).toBeTruthy();
  expect(sent[0]?.body).toMatchObject({ title: "Piku", state: "done" });
});

test("a picture that was not found at first can be looked for again", async () => {
  board.items = [{ ...PIKU, title: "challengers", me_too: [] }];
  open();
  await userEvent.click(await screen.findByRole("button", { name: "Find its picture" }));
  expect(await screen.findByText(/couldn’t find a picture/)).toBeTruthy();
  forgetCovers();
  covers = [{ ...FOUND, title: "Challengers" }];
  await userEvent.click(screen.getByRole("button", { name: "Find its picture" }));
  await waitFor(() => expect(sent[0]?.body).toMatchObject({ title: "Challengers", picture: POSTER }));
});

test("which of what Wikipedia finds is a film", async () => {
  const page = (title: string, index: number, description: string, source?: string) => ({
    title, index, description, thumbnail: source && { source },
  });
  const pages = [
    page("Challengers (soundtrack)", 5, "2024 soundtrack album by Trent Reznor"),
    page("Challengers (film)", 1, "2024 film by Luca Guadagnino", `${POSTER}?utm_source=x`),
    page("Dune (1984 film)", 2, "American space opera by David Lynch", "https://evil.test/a.jpg"),
    page("Dune: Part Two", 3, "Film by Denis Villeneuve", "https://thumb.wikimedia.org/wikipedia/en/a/a1/D.jpg"),
    page("List of Hindi films of 2027", 4, ""),
    page("Ritesh Batra", 6, "Indian film director"),
  ];
  vi.stubGlobal("fetch", async () => json({ query: { pages } }));
  expect(await findCovers("film", "challengers")).toEqual([
    { title: "Challengers", byline: "Luca Guadagnino", year: 2024, picture: POSTER },
    { title: "Dune", byline: "David Lynch", year: 1984, picture: null },
    { title: "Dune: Part Two", byline: "Denis Villeneuve", year: null, picture: "https://thumb.wikimedia.org/wikipedia/en/a/a1/D.jpg" },
  ]);
});

test("a well-known book comes from Wikipedia alone", async () => {
  const cover = "https://upload.wikimedia.org/wikipedia/en/c/c4/TheAlchemist.jpg";
  const asked: string[] = [];
  vi.stubGlobal("fetch", async (path: string) => {
    asked.push(path);
    const pages = [
      { title: "Paulo Coelho", index: 1, description: "Brazilian lyricist and novelist" },
      { title: "Bloodlines (book series)", index: 2, description: "Book series by Richelle Mead" },
      { title: "The Alchemist (novel)", index: 3, description: "1988 novel by Paulo Coelho", thumbnail: { source: cover } },
    ];
    return json({ query: { pages } });
  });
  expect(await findCovers("book", "the alchemist")).toEqual([
    { title: "The Alchemist", byline: "Paulo Coelho", year: 1988, picture: cover },
  ]);
  expect(asked).toHaveLength(1);
});

test("any other book comes from Open Library, with its writer and cover", async () => {
  const docs = [{ title: "The Hobbit", author_name: ["J.R.R. Tolkien"], first_publish_year: 1937, cover_i: 14 }, { title: "B" }];
  vi.stubGlobal("fetch", async () => json({ docs }));
  expect(await findCovers("book", "the hobbit")).toEqual([
    { title: "The Hobbit", byline: "J.R.R. Tolkien", year: 1937, picture: "https://covers.openlibrary.org/b/id/14-L.jpg" },
    { title: "B", byline: null, year: null, picture: null },
  ]);
});

test("when the search is turned away it is tried once more, and never kept as nothing", async () => {
  covers = [FOUND];
  isBusyThere = true;
  setTimeout(() => (isBusyThere = false), 500);
  expect(await findCovers("film", "Piku")).toHaveLength(1);
});

test("a typed name goes up as it is, for everyone linked", async () => {
  open();
  expect(await screen.findByText("Riya will see this.")).toBeTruthy();
  expect(screen.getByRole("button", { name: "Add to your board" })).toHaveProperty("disabled", true);
  await userEvent.type(nameBox(), "  The Hobbit ");
  await userEvent.click(screen.getByRole("button", { name: "Book" }));
  await add();
  await waitFor(() => expect(nameBox()).toHaveProperty("value", ""));
  expect(sent).toEqual([
    {
      method: "POST",
      path: "/v1/board",
      body: {
        kind: "book", title: "The Hobbit", byline: null, year: null, picture: null, link: null,
        is_private: false, state: "want", rating: null, review: null,
      },
    },
  ]);
});

test("a pasted link fills in the name, which can be put right", async () => {
  open();
  await userEvent.click(nameBox());
  await userEvent.paste("https://www.goodreads.com/book/show/5907.The_Hobbit");
  const name = screen.getByLabelText(/What is it called/);
  expect(name).toHaveProperty("value", "The Hobbit");
  expect(screen.getByRole("button", { name: "Book" }).getAttribute("aria-pressed")).toBe("true");
  await userEvent.type(name, " again");
  await add();
  expect(sent[0]?.body).toMatchObject({
    title: "The Hobbit again",
    link: "https://www.goodreads.com/book/show/5907.The_Hobbit",
  });
});

test("the film by that name is picked with its poster, and another can be tapped", async () => {
  covers = [FOUND, { ...FOUND, title: "Piku 2", year: 2020 }];
  open();
  await userEvent.type(nameBox(), "piku");
  const first = await screen.findByRole("button", { name: "Piku, 2015" });
  expect(first.getAttribute("aria-pressed")).toBe("true");
  expect(first.querySelector("img")?.getAttribute("src")).toBe(POSTER);
  await add();
  expect(sent[0]?.body).toMatchObject(FOUND);

  await userEvent.type(nameBox(), "piku");
  await userEvent.click(await screen.findByRole("button", { name: "Piku 2, 2020" }));
  await add();
  expect(sent[1]?.body).toMatchObject({ title: "Piku 2", year: 2020 });
});

test("adding it before the search is done still brings the poster", async () => {
  covers = [FOUND];
  open();
  await userEvent.click(nameBox());
  await userEvent.paste("piku");
  expect(screen.getByText("Looking for its picture…")).toBeTruthy();
  await add();
  await waitFor(() => expect(sent[0]?.body).toMatchObject(FOUND));
});

test("none of those found can be right", async () => {
  covers = [FOUND];
  open();
  await userEvent.type(nameBox(), "Piku");
  await userEvent.click(await screen.findByRole("button", { name: "Piku, 2015" }));
  await add();
  expect(sent[0]?.body).toMatchObject({ title: "Piku", byline: null, picture: null });
});

test("something can be kept to yourself, before or after", async () => {
  board.items = [{ ...PIKU, me_too: [] }];
  open();
  expect(await screen.findByText("Riya can see this.")).toBeTruthy();
  board.items = [{ ...PIKU, is_private: true, me_too: [] }];
  await userEvent.click(screen.getByRole("button", { name: "Keep it to myself" }));
  expect(await screen.findByText("Only you see this.")).toBeTruthy();
  expect(sent[0]).toMatchObject({ method: "PUT", path: "/v1/board/i1", body: { is_private: true, title: "Piku" } });

  await userEvent.type(nameBox(), "Zoo");
  await userEvent.click(screen.getByRole("checkbox", { name: /Keep it to myself/ }));
  await add();
  expect(sent[1]?.body).toMatchObject({ title: "Zoo", is_private: true });
});

test("what a link says about itself", () => {
  const guess = (text: string) => guessFrom(pastedLink(text) as URL);
  expect(guess("letterboxd.com/film/piku/")).toEqual({ kind: "film", title: "Piku" });
  expect(guess("https://letterboxd.com/someone/film/the-lunchbox/")).toEqual({ kind: "film", title: "The Lunchbox" });
  expect(guess("https://letterboxd.com/film/don-2006/").title).toBe("Don");
  expect(guess("https://letterboxd.com/someone/").title).toBe("");
  expect(guess("https://www.goodreads.com/book/show/5907-the-hobbit").title).toBe("The Hobbit");
  expect(guess("https://www.district.in/events/x")).toEqual({ kind: "outing", title: "" });
  expect(guess("https://notletterboxd.com/film/piku/")).toEqual({ kind: null, title: "" });
  expect(pastedLink("http://a.test/x")?.href).toBe("https://a.test/x");
  for (const name of ["Piku", "3 Idiots", "Dr. Strangelove", "S.W.A.T", "javascript:alert(1)", "9/11"]) {
    expect(pastedLink(name)).toBeNull();
  }
  expect(whereToLook(PIKU).href).toBe("https://letterboxd.com/search/films/Piku/");
  expect(whereToLook({ ...PIKU, link: "https://www.a.test/x" })).toEqual({ href: "https://www.a.test/x", site: "a.test" });
});

test("when they say me too, the owner can find a time", async () => {
  board.items = [{ ...PIKU, kind: "book", title: "The Hobbit", me_too: [RIYA] }];
  open();
  expect(await screen.findByText("Riya wants to, too")).toBeTruthy();
  await userEvent.click(screen.getByRole("button", { name: "Find a time with Riya" }));
  expect(screen.getByText("chat: I want to talk to Riya this week about The Hobbit")).toBeTruthy();
});

test("a review has stars and words, and says first who will see it", async () => {
  board.items = [{ ...PIKU, me_too: [] }];
  open();
  const card = within((await screen.findByRole("heading", { name: "Piku" })).closest("li") as HTMLElement);
  await userEvent.click(card.getByRole("button", { name: "I’ve watched it" }));
  expect(card.getByText("Riya will see this.")).toBeTruthy();
  await userEvent.click(card.getByRole("button", { name: "4 stars" }));
  await userEvent.type(card.getByLabelText(/A few words/), "Lovely");
  board.items = [{ ...PIKU, state: "done", rating: 4, review: "Lovely", me_too: [] }];
  await userEvent.click(card.getByRole("button", { name: "Save" }));
  expect(sent[0]?.body).toMatchObject({ title: "Piku", state: "done", rating: 4, review: "Lovely" });
  await userEvent.click(await screen.findByRole("button", { name: "Done (1)" }));
  expect(screen.getByRole("img", { name: "4 stars" })).toBeTruthy();
  expect(screen.getByText("Lovely")).toBeTruthy();
});

test("removing needs a second yes, and a refusal is shown", async () => {
  board.items = [{ ...PIKU, me_too: [] }];
  open();
  const card = within((await screen.findByRole("heading", { name: "Piku" })).closest("li") as HTMLElement);
  await userEvent.click(card.getByRole("button", { name: "Remove" }));
  expect(sent).toEqual([]);
  refusal = "This isn't on the board any more.";
  await userEvent.click(card.getByRole("button", { name: "Yes, remove it" }));
  expect((await card.findByRole("alert")).textContent).toBe(refusal);
});

// Explore: what the people you're linked with have on their boards.

test("explore shows what a friend watched and thought, in place of the samples", async () => {
  board.shared = [{ ...PIKU, ...FOUND, ...RIYA, me_too: false, state: "done", rating: 4, review: "Lovely" }];
  open("/explore");
  const cover = await screen.findByRole("button", { name: "Piku, Shoojit Sarcar" });
  expect(cover.querySelector("img")?.getAttribute("src")).toBe(POSTER);
  expect(screen.getByText(/Riya watched this\s+★★★★☆\s+“Lovely”/)).toBeTruthy();
  expect(screen.queryByRole("button", { name: /The Lunchbox/ })).toBeNull();
  await userEvent.click(screen.getByRole("button", { name: "Talk about it with Riya" }));
  expect(screen.getByText("chat: I want to talk to Riya this week about Piku")).toBeTruthy();
});

test("me too on what they want to do, then a time is asked for in the chat", async () => {
  board.shared = [{ ...PIKU, ...RIYA, me_too: false }];
  open("/explore");
  expect(await screen.findByText("Riya wants to watch this")).toBeTruthy();
  expect(screen.queryByRole("button", { name: "Find a time with Riya" })).toBeNull();
  board.shared = [{ ...PIKU, ...RIYA, me_too: true }];
  await userEvent.click(screen.getByRole("button", { name: "Me too" }));
  await userEvent.click(await screen.findByRole("button", { name: "Find a time with Riya" }));
  expect(screen.getByText("chat: I want to meet Riya this week to watch Piku")).toBeTruthy();
  expect(sent.map(({ method, path }) => `${method} ${path}`)).toEqual(["PUT /v1/board/i1/me-too"]);
});

test("theirs goes on your own board without their review", async () => {
  board.shared = [{ ...PIKU, ...FOUND, ...RIYA, me_too: false, state: "done", rating: 4, review: "Lovely" }];
  open("/explore");
  await screen.findByText(/Riya watched this/);
  board.items = [{ ...PIKU, ...FOUND, id: "i2", me_too: [] }];
  await userEvent.click(screen.getByRole("button", { name: "Add to my board" }));
  expect(await screen.findByText("On your board")).toBeTruthy();
  expect(sent[0]?.body).toMatchObject({ ...FOUND, state: "want", rating: null, review: null });
});

test("in Hindi too", async () => {
  board.shared = [{ ...PIKU, ...RIYA, me_too: true }];
  open("/explore", "hi-IN");
  await userEvent.click(await screen.findByRole("button", { name: "Riya के साथ समय ढूँढें" }));
  expect(screen.getByText("chat: इस हफ़्ते Riya से मिलना है, साथ में Piku देखने के लिए")).toBeTruthy();
});
