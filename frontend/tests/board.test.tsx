import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes, useLocation } from "react-router-dom";
import { beforeEach, expect, test, vi } from "vitest";
import type { About, Board, Item } from "../src/features/board/api";
import { BoardPage } from "../src/features/board/BoardPage";
import { findCovers, forgetCovers } from "../src/features/board/covers";
import { addedOn } from "../src/features/board/dates";
import { guessFrom, pastedLink, whereToLook } from "../src/features/board/links";
import { ExplorePage } from "../src/features/home/ExplorePage";
import { WordsProvider, wordsFor } from "../src/voice/words";
import { json } from "./media";

const PIKU: Item = {
  id: "i1", kind: "film", title: "Piku", byline: null, year: null, picture: null, link: null,
  is_private: false, state: "want", rating: null, review: null, dedicated_to: null,
  created_at: "2026-12-29T09:30:00Z",
};
const RIYA = { person_id: "p1", nickname: "Riya", watch: null };
const BOOKED = { start: "2026-12-30T13:30:00Z", join_url: "https://meet.google.com/abc-defg-hij" };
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
/** What Apple finds for a song and for an album, and what Spotify says about a link. */
let apple: { song: unknown[]; album: unknown[] };
let spotify: unknown;

beforeEach(() => {
  board = { items: [], shared: [], linked: [RIYA] };
  covers = [];
  isBusyThere = false;
  sent = [];
  refusal = null;
  apple = { song: [], album: [] };
  spotify = null;
  forgetCovers();
  vi.stubGlobal("fetch", async (path: string, init: RequestInit = {}) => {
    const method = init.method ?? "GET";
    if (path.startsWith("https://en.wikipedia.org/")) {
      return isBusyThere ? json({}, 429) : json({ query: { pages: covers.map(asPage) } });
    }
    if (path.startsWith("https://openlibrary.org/")) return json({ docs: [] });
    if (path.startsWith("https://itunes.apple.com/")) {
      const entity = new URL(path).searchParams.get("entity") as "song" | "album";
      return json({ results: apple[entity] });
    }
    if (path.startsWith("https://open.spotify.com/oembed")) return spotify ? json(spotify) : json({}, 404);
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
  await userEvent.click(await screen.findByRole("switch", { name: "I want to watch it" }));
  expect(screen.getByRole("switch", { name: "I’ve watched it" })).toHaveProperty("checked", true);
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
  expect(await screen.findByText("Linked people will see this")).toBeTruthy();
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
        is_private: false, state: "want", rating: null, review: null, dedicated_to: null,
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
  const one = await card("Piku");
  const keep = one.getByRole("switch", { name: "Keep it to myself" }) as HTMLInputElement;
  expect(keep.checked).toBe(false);
  expect(one.getByText("Linked people can see this")).toBeTruthy();
  board.items = [{ ...PIKU, is_private: true, me_too: [] }];
  await userEvent.click(keep);
  expect(await one.findByText("Only you can see this")).toBeTruthy();
  expect(sent[0]).toMatchObject({ method: "PUT", path: "/v1/board/i1", body: { is_private: true, title: "Piku" } });
  // And back again: the same switch, and nothing else moves.
  board.items = [{ ...PIKU, is_private: false, me_too: [] }];
  await userEvent.click(one.getByRole("switch", { name: "Keep it to myself" }));
  expect(await one.findByText("Linked people can see this")).toBeTruthy();
  expect(sent[1]).toMatchObject({ method: "PUT", body: { is_private: false } });

  await userEvent.type(nameBox(), "Zoo");
  // The form has its own switch, apart from the one on the card.
  const form = within(screen.getByRole("button", { name: "Add to your board" }).closest("form") as HTMLElement);
  await userEvent.click(form.getByRole("switch", { name: /Keep it to myself/ }));
  await add();
  expect(sent[2]?.body).toMatchObject({ title: "Zoo", is_private: true });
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
  expect(card.getByText("Linked people will see this.")).toBeTruthy();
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
  await userEvent.click(screen.getByRole("button", { name: "Call Riya about this" }));
  expect(screen.getByText("chat: I want to talk to Riya this week about Piku")).toBeTruthy();
});

test("me too on what they want to do, then a time is asked for in the chat", async () => {
  board.shared = [{ ...PIKU, ...RIYA, kind: "outing", me_too: false }];
  open("/explore");
  expect(await screen.findByText("Riya wants to go here")).toBeTruthy();
  expect(screen.queryByRole("button", { name: "Find a time with Riya" })).toBeNull();
  board.shared = [{ ...PIKU, ...RIYA, kind: "outing", me_too: true }];
  await userEvent.click(screen.getByRole("button", { name: "Me too" }));
  await userEvent.click(await screen.findByRole("button", { name: "Find a time with Riya" }));
  expect(screen.getByText("chat: I want to meet Riya this week for Piku")).toBeTruthy();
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

test("one tap books a film on Google Meet, and shows when with the link", async () => {
  board.items = [{ ...PIKU, me_too: [RIYA] }];
  open();
  const button = await screen.findByRole("button", { name: "Watch with Riya on Google Meet" });
  expect(screen.queryByRole("button", { name: "Find a time with Riya" })).toBeNull();
  board.items = [{ ...PIKU, me_too: [{ ...RIYA, watch: BOOKED }] }];
  await userEvent.click(button);
  expect(await screen.findByText("You and Riya are watching this on Google Meet")).toBeTruthy();
  expect(screen.getByText(/30 December/)).toBeTruthy();
  expect(screen.getByRole("link", { name: "Open Google Meet" }).getAttribute("href")).toBe(BOOKED.join_url);
  expect(sent).toEqual([{ method: "POST", path: "/v1/board/i1/watch", body: { person_id: "p1" } }]);
});

test("a film that finds no time says so, and can be tried again", async () => {
  board.items = [{ ...PIKU, me_too: [RIYA] }];
  refusal = "Your agent couldn't find a time.";
  open();
  await userEvent.click(await screen.findByRole("button", { name: "Watch with Riya on Google Meet" }));
  expect((await screen.findByRole("alert")).textContent).toBe(refusal);
  expect(screen.getByRole("button", { name: "Watch with Riya on Google Meet" })).toBeTruthy();
});

test("a film on their board is booked from Explore, and says so when there is no Meet link", async () => {
  board.shared = [{ ...PIKU, ...RIYA, me_too: true }];
  open("/explore");
  const button = await screen.findByRole("button", { name: "Watch with Riya on Google Meet" });
  board.shared = [{ ...PIKU, ...RIYA, me_too: true, watch: { ...BOOKED, join_url: null } }];
  await userEvent.click(button);
  expect(await screen.findByText(/There is no Meet link yet/)).toBeTruthy();
  expect(screen.queryByRole("link", { name: "Open Google Meet" })).toBeNull();
});

test("in Hindi too", async () => {
  board.shared = [{ ...PIKU, ...RIYA, me_too: true }];
  open("/explore", "hi-IN");
  expect(await screen.findByRole("button", { name: "Riya के साथ Google Meet पर देखें" })).toBeTruthy();
});

test("an outing is asked for in Hindi too", async () => {
  board.shared = [{ ...PIKU, ...RIYA, kind: "outing", me_too: true }];
  open("/explore", "hi-IN");
  await userEvent.click(await screen.findByRole("button", { name: "Riya के साथ समय ढूँढें" }));
  expect(screen.getByText("chat: इस हफ़्ते Riya से मिलना है, साथ में Piku जाने के लिए")).toBeTruthy();
});


// Music: songs and albums, as one kind.

const ART = "https://is1-ssl.mzstatic.com/image/thumb/Music221/v4/bb/23/e5/cover.jpg/100x100bb.jpg";
const BIG_ART = "https://is1-ssl.mzstatic.com/image/thumb/Music221/v4/bb/23/e5/cover.jpg/400x400bb.jpg";
const SONG = {
  trackName: "Tum Hi Ho", artistName: "Arijit Singh", releaseDate: "2013-04-16T07:00:00Z", artworkUrl100: ART,
  trackViewUrl: "https://music.apple.com/in/album/tum-hi-ho/1073359?i=1073363&uo=4",
};
const ALBUM = {
  collectionName: "Aashiqui 2", artistName: "Mithoon", releaseDate: "2013-04-08T07:00:00Z", artworkUrl100: ART,
  collectionViewUrl: "https://music.apple.com/in/album/aashiqui-2/1073359?uo=4",
};

test("a song and an album by this name are found on Apple, with a larger cover and where to listen", async () => {
  apple = { song: [SONG, { artistName: "No title" }], album: [ALBUM] };
  expect(await findCovers("music", "tum hi ho")).toEqual([
    {
      title: "Tum Hi Ho", byline: "Arijit Singh", year: 2013, picture: BIG_ART, what: "song",
      // Without Apple's tracking, and still pointing at the song inside its album.
      link: "https://music.apple.com/in/album/tum-hi-ho/1073359?i=1073363",
    },
    { title: "Aashiqui 2", byline: "Mithoon", year: 2013, picture: BIG_ART, what: "album", link: "https://music.apple.com/in/album/aashiqui-2/1073359" },
  ]);
});

test("a cover or a link that is not Apple's is not taken", async () => {
  apple = {
    song: [{ ...SONG, artworkUrl100: "https://evil.test/a/100x100bb.jpg", trackViewUrl: "https://evil.test/song" }],
    album: [],
  };
  expect(await findCovers("music", "tum hi ho")).toEqual([
    { title: "Tum Hi Ho", byline: "Arijit Singh", year: 2013, picture: null, what: "song", link: null },
  ]);
});

test("music goes up with its cover and a link to listen", async () => {
  apple = { song: [SONG], album: [ALBUM] };
  open();
  await userEvent.click(screen.getByRole("button", { name: "Music" }));
  await userEvent.type(nameBox(), "Tum Hi Ho");
  expect(await screen.findByRole("button", { name: "Tum Hi Ho · Arijit Singh · 2013 · Song" })).toBeTruthy();
  expect(screen.getByRole("button", { name: "Aashiqui 2 · Mithoon · 2013 · Album" })).toBeTruthy();
  await add();
  await waitFor(() => expect(sent).toHaveLength(1));
  expect(sent[0]?.body).toEqual({
    kind: "music", title: "Tum Hi Ho", byline: "Arijit Singh", year: 2013, picture: BIG_ART,
    link: "https://music.apple.com/in/album/tum-hi-ho/1073359?i=1073363",
    is_private: false, state: "want", rating: null, review: null, dedicated_to: null,
  });
});

// Who it is for: a heart on the card, for anything.

const card = async (title: string) =>
  within((await screen.findByRole("heading", { name: title })).closest("li") as HTMLElement);

test("the form does not ask who it is for, as that is said on the card afterwards", async () => {
  open();
  for (const kind of ["Film", "Book", "Music", "Outing"]) {
    await userEvent.click(screen.getByRole("button", { name: kind }));
    expect(screen.queryByLabelText(/Who is it for/)).toBeNull();
  }
  await userEvent.type(nameBox(), "Piku");
  await userEvent.click(screen.getByRole("button", { name: "Film" }));
  await add();
  await waitFor(() => expect(sent).toHaveLength(1));
  expect(sent[0]?.body).toMatchObject({ kind: "film", dedicated_to: null });
});

test.each([
  ["film", "Piku"],
  ["book", "The Hobbit"],
  ["music", "Tum Hi Ho"],
  ["outing", "Kala Ghoda Festival"],
] as const)("a %s can be for someone, by the heart on its card", async (kind, title) => {
  board.items = [{ ...PIKU, kind, title, me_too: [] }];
  open();
  const one = await card(title);
  await userEvent.click(one.getByRole("button", { name: "Dedicate it to someone" }));
  await userEvent.type(one.getByLabelText(/Who is it for/), "  Dadi ");
  await userEvent.click(one.getByRole("button", { name: "Save" }));
  await waitFor(() => expect(sent).toHaveLength(1));
  expect(sent[0]).toMatchObject({ method: "PUT", path: "/v1/board/i1", body: { kind, title, dedicated_to: "Dadi" } });
});

test("who it is for is shown, can be changed, and can be taken off", async () => {
  board.items = [{ ...PIKU, dedicated_to: "Dadi", me_too: [] }];
  open();
  const one = await card("Piku");
  expect(one.getByText("For Dadi")).toBeTruthy();
  await userEvent.click(one.getByRole("button", { name: "Dedicated, for Dadi. Change it" }));
  expect((one.getByLabelText(/Who is it for/) as HTMLInputElement).value).toBe("Dadi");
  await userEvent.clear(one.getByLabelText(/Who is it for/));
  await userEvent.type(one.getByLabelText(/Who is it for/), "Nana");
  await userEvent.click(one.getByRole("button", { name: "Save" }));
  await waitFor(() => expect(sent[0]?.body).toMatchObject({ dedicated_to: "Nana" }));

  await userEvent.click(one.getByRole("button", { name: "Dedicated, for Dadi. Change it" }));
  await userEvent.click(one.getByRole("button", { name: "Take it off" }));
  await waitFor(() => expect(sent[1]?.body).toMatchObject({ dedicated_to: null }));
});

test("with nobody named there is no way to take anyone off", async () => {
  board.items = [{ ...PIKU, me_too: [] }];
  open();
  const one = await card("Piku");
  await userEvent.click(one.getByRole("button", { name: "Dedicate it to someone" }));
  expect(one.queryByRole("button", { name: "Take it off" })).toBeNull();
  await userEvent.click(one.getByRole("button", { name: "Cancel" }));
  expect(one.queryByLabelText(/Who is it for/)).toBeNull();
  expect(sent).toHaveLength(0);
});

test("a pasted Spotify link is read for its name and cover", async () => {
  spotify = { title: "Tum Hi Ho", thumbnail_url: "https://image-cdn-ak.spotifycdn.com/image/ab67616d00001e02aaaa" };
  open();
  await userEvent.type(nameBox(), "https://open.spotify.com/track/4cOdK2wGLETKBW3PvgPWqT?si=tracking");
  await waitFor(() => expect((screen.getByLabelText(/What is it called/) as HTMLInputElement).value).toBe("Tum Hi Ho"));
  expect(screen.getByRole("button", { name: "Music", pressed: true })).toBeTruthy();
  await add();
  await waitFor(() => expect(sent).toHaveLength(1));
  expect(sent[0]?.body).toMatchObject({
    kind: "music", title: "Tum Hi Ho",
    picture: "https://image-cdn-ak.spotifycdn.com/image/ab67616d00001e02aaaa",
    link: "https://open.spotify.com/track/4cOdK2wGLETKBW3PvgPWqT?si=tracking",
  });
});

test("a Spotify link that will not say what it is still goes up, as a link", async () => {
  open();
  await userEvent.type(nameBox(), "https://open.spotify.com/track/4cOdK2wGLETKBW3PvgPWqT");
  await userEvent.type(screen.getByLabelText(/What is it called/), "Tum Hi Ho");
  await add();
  await waitFor(() => expect(sent).toHaveLength(1));
  expect(sent[0]?.body).toMatchObject({ kind: "music", title: "Tum Hi Ho", picture: null });
});

test("what a music link says about itself, and where to listen without one", () => {
  const guess = (text: string) => guessFrom(pastedLink(text) as URL);
  expect(guess("https://open.spotify.com/track/4cOdK2wGLETKBW3PvgPWqT")).toEqual({ kind: "music", title: "" });
  expect(guess("https://music.apple.com/in/album/tum-hi-ho/1073359?i=1")).toEqual({ kind: "music", title: "Tum Hi Ho" });
  expect(whereToLook({ ...PIKU, kind: "music", title: "Tum Hi Ho" })).toEqual({
    href: "https://open.spotify.com/search/Tum%20Hi%20Ho",
    site: "Spotify",
  });
});

test("music on the board shows who it is for, and Explore shows it to the others", async () => {
  const tum = { ...PIKU, kind: "music" as const, title: "Tum Hi Ho", byline: "Arijit Singh", dedicated_to: "Dadi" };
  board.items = [{ ...tum, me_too: [] }];
  board.shared = [{ ...tum, id: "i2", dedicated_to: "Nana", ...RIYA, me_too: false }];
  open();
  expect(await screen.findByText("For Dadi")).toBeTruthy();
  cleanup();
  open("/explore");
  // Both are lines of the same caption.
  expect(await screen.findByText(/Riya wants to listen to this\s+For Nana/)).toBeTruthy();
});

test("listening together is a call in the chat, in either language", async () => {
  board.items = [{ ...PIKU, kind: "music", title: "Tum Hi Ho", me_too: [RIYA] }];
  open();
  await userEvent.click(await screen.findByRole("button", { name: "Find a time with Riya" }));
  expect(screen.getByText("chat: I want to talk to Riya this week about Tum Hi Ho")).toBeTruthy();
});

test("on what they want to do, the main thing is to call them, and me too is beside it", async () => {
  board.shared = [{ ...PIKU, ...RIYA, me_too: false }];
  open("/explore");
  await userEvent.click(await screen.findByRole("button", { name: "Call Riya about this" }));
  expect(screen.getByText("chat: I want to talk to Riya this week about Piku")).toBeTruthy();
  // Nothing was said to them: it is only written in the chat.
  expect(sent).toHaveLength(0);
});

test("the call button is there on every kind of thing, in Hindi too", async () => {
  board.shared = [
    { ...PIKU, ...RIYA, kind: "music", title: "Tum Hi Ho", me_too: false },
  ];
  open("/explore", "hi-IN");
  expect(await screen.findByRole("button", { name: "Riya को इस बारे में फ़ोन करें" })).toBeTruthy();
});

// The switches, the dates, the caption on the heart, and where the link to Explore is.

test("whether you have is one switch whose words follow it, beside the one for keeping it to yourself", async () => {
  open();
  const done = screen.getByRole("switch", { name: "I want to watch it" }) as HTMLInputElement;
  expect(done.checked).toBe(false);
  // Both are on one row.
  const row = done.closest(".board__switches") as HTMLElement;
  expect(within(row).getByRole("switch", { name: "Keep it to myself" })).toBeTruthy();

  await userEvent.click(done);
  expect(screen.getByRole("switch", { name: "I’ve watched it" })).toHaveProperty("checked", true);
  await userEvent.click(screen.getByRole("button", { name: "Music" }));
  expect(screen.getByRole("switch", { name: "I’ve listened" })).toBeTruthy();
  await userEvent.click(screen.getByRole("switch", { name: "I’ve listened" }));
  expect(screen.getByRole("switch", { name: "I want to listen" })).toHaveProperty("checked", false);
});

test("who may see it is said in general by the words of the switch itself, and follows it", async () => {
  open();
  const keep = (await screen.findByRole("switch", { name: "Keep it to myself" })) as HTMLInputElement;
  expect(keep.checked).toBe(false);
  expect(screen.getByText("Linked people will see this")).toBeTruthy();
  await userEvent.click(keep);
  expect(keep.checked).toBe(true);
  expect(screen.getByText("Only you will see this")).toBeTruthy();
  expect(screen.queryByText("Linked people will see this")).toBeNull();
  // It says who in general, never by name, and nothing is said again under the switches.
  expect(screen.queryByText(/Riya will see this/)).toBeNull();
});

test("a date, in the language of the app, with the year only when it was not this year", () => {
  const now = new Date("2026-12-30T10:00:00Z");
  expect(addedOn("2026-12-29T09:30:00Z", "en-IN", now)).toBe("29 Dec");
  expect(addedOn("2025-03-04T09:30:00Z", "en-IN", now)).toBe("4 Mar 2025");
  expect(addedOn("2026-12-29T09:30:00Z", "hi-IN", now)).toContain("29");
});

test("a missing or unreadable date shows nothing, and never breaks the page", async () => {
  expect(addedOn(undefined, "en-IN")).toBe("");
  expect(addedOn(null, "en-IN")).toBe("");
  expect(addedOn("", "en-IN")).toBe("");
  expect(addedOn("not a date", "en-IN")).toBe("");
  // From a server that has not been restarted since the date was added.
  const { created_at: _gone, ...old } = PIKU;
  board.items = [{ ...(old as Item), me_too: [] }];
  open();
  expect(await screen.findByRole("heading", { name: "Piku" })).toBeTruthy();
  expect(screen.queryByText(/^Added /)).toBeNull();
});

test("each card says when it went up", async () => {
  board.items = [{ ...PIKU, me_too: [] }];
  open();
  expect(await screen.findByText(/^Added \d{1,2} \w{3}( \d{4})?$/)).toBeTruthy();
});

test("the heart has its word, which changes once someone is named", async () => {
  board.items = [
    { ...PIKU, me_too: [] },
    { ...PIKU, id: "i2", title: "Dune", dedicated_to: "Nana", me_too: [] },
  ];
  open();
  const first = await card("Piku");
  expect(first.getByText("Dedicate")).toBeTruthy();
  const second = await card("Dune");
  expect(second.getByText("Dedicated")).toBeTruthy();
});

test("the way to what others put up is at the top, by the title, and not at the bottom", async () => {
  board.items = [{ ...PIKU, me_too: [] }];
  open();
  const link = await screen.findByRole("link", { name: /See what your people put up/ });
  const title = screen.getByRole("heading", { name: "Your board" });
  const list = screen.getByRole("button", { name: /Want to \(1\)/ });
  expect(title.compareDocumentPosition(link) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  expect(link.compareDocumentPosition(list) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
});

test("the buttons on a card keep their places, whatever its privacy switch says", async () => {
  board.items = [{ ...PIKU, state: "done", rating: 4, review: "Lovely", me_too: [] }];
  open("/board");
  await userEvent.click(await screen.findByRole("button", { name: "Done (1)" }));
  const one = await card("Piku");
  const labels = () => one.getAllByRole("button").map((button) => button.textContent);
  const before = labels();
  board.items = [{ ...PIKU, state: "done", rating: 4, review: "Lovely", is_private: true, me_too: [] }];
  await userEvent.click(one.getByRole("switch", { name: "Keep it to myself" }));
  await one.findByText("Only you can see this");
  // The same buttons, with the same words, so that nothing moves under a finger.
  expect(labels()).toEqual(before);
  expect(before).toContain("Move to Want to");
  expect(before).toContain("Remove");
  expect(before.some((text) => /myself|my people/.test(text ?? ""))).toBe(false);
});

// Explore's filters: every kind is always there, and one with nothing in it says so.

test("explore always offers all five, and one with nothing in it says so instead of going blank", async () => {
  board.shared = [{ ...PIKU, ...FOUND, ...RIYA, me_too: false }];
  open("/explore");
  await screen.findByRole("button", { name: "Piku, Shoojit Sarcar" });
  const tabs = screen.getAllByRole("tab").map((tab) => tab.textContent);
  expect(tabs).toEqual(["All", "Books", "Films", "Music", "Outings"]);

  await userEvent.click(screen.getByRole("tab", { name: "Music" }));
  expect(screen.getByText("Nothing under Music yet.")).toBeTruthy();
  expect(screen.queryByRole("button", { name: "Piku, Shoojit Sarcar" })).toBeNull();
  // The tabs are still there to go back with.
  await userEvent.click(screen.getByRole("tab", { name: "Films" }));
  expect(await screen.findByRole("button", { name: "Piku, Shoojit Sarcar" })).toBeTruthy();
});

test("music and outings from your people are found under their own tabs", async () => {
  board.shared = [
    { ...PIKU, ...RIYA, kind: "music", title: "Tum Hi Ho", me_too: false },
    { ...PIKU, ...RIYA, id: "i2", kind: "outing", title: "Kala Ghoda Festival", me_too: false },
  ];
  open("/explore");
  await userEvent.click(await screen.findByRole("tab", { name: "Outings" }));
  expect(screen.getAllByText("Kala Ghoda Festival").length).toBeGreaterThan(0);
  await userEvent.click(screen.getByRole("tab", { name: "Music" }));
  expect(screen.getAllByText("Tum Hi Ho").length).toBeGreaterThan(0);
  expect(screen.queryByText("Kala Ghoda Festival")).toBeNull();
});

test("in Hindi the empty tab says so too", async () => {
  board.shared = [{ ...PIKU, ...RIYA, me_too: false }];
  open("/explore", "hi-IN");
  await userEvent.click(await screen.findByRole("tab", { name: "संगीत" }));
  expect(screen.getByText("संगीत में अभी कुछ नहीं है।")).toBeTruthy();
});

// "Tell Dadi": what is written in the chat once someone is named, so that they can be told.

test("a dedicated item can tell the one it is for, through a draft in the chat that is sent only on their yes", async () => {
  board.items = [{ ...PIKU, kind: "music", title: "Tum Hi Ho", dedicated_to: "Dadi", me_too: [] }];
  open();
  await userEvent.click(await screen.findByRole("button", { name: "Tell Dadi" }));
  expect(screen.getByText("chat: Tell Dadi I dedicated Tum Hi Ho to you")).toBeTruthy();
  // Written for them to look over. Nothing has been sent to anyone.
  expect(sent).toHaveLength(0);
});

test("with nobody named there is nobody to tell", async () => {
  board.items = [{ ...PIKU, me_too: [] }];
  open();
  await screen.findByRole("heading", { name: "Piku" });
  expect(screen.queryByRole("button", { name: /^Tell / })).toBeNull();
});

test("a film or a book can tell them too, and the draft is in Hindi in Hindi", async () => {
  board.items = [{ ...PIKU, dedicated_to: "दादी", me_too: [] }];
  open("/board", "hi-IN");
  await userEvent.click(await screen.findByRole("button", { name: "दादी को बताएँ" }));
  expect(screen.getByText("chat: दादी को बताना कि मैंने Piku आपके नाम किया है")).toBeTruthy();
});

test("naming someone for the first time brings the button up at once", async () => {
  board.items = [{ ...PIKU, me_too: [] }];
  open();
  const one = await card("Piku");
  await userEvent.click(one.getByRole("button", { name: "Dedicate it to someone" }));
  await userEvent.type(one.getByLabelText(/Who is it for/), "Nana");
  board.items = [{ ...PIKU, dedicated_to: "Nana", me_too: [] }];
  await userEvent.click(one.getByRole("button", { name: "Save" }));
  expect(await one.findByRole("button", { name: "Tell Nana" })).toBeTruthy();
});
