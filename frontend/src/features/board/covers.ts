import type { About, Kind } from "./api";

/** What a search finds: the work itself, and for music which it is and where to listen to it. */
export interface Cover extends About {
  what?: "song" | "album";
  link?: string | null;
}

/*
 * Finds a film or a book on Wikipedia with its poster or cover, and books that it doesn't have on
 * Open Library, which has far more of them and is slow. Songs and albums are found on Apple's search,
 * which gives their cover and a link too, and a pasted Spotify link is read through Spotify's own
 * oEmbed. All are free and need no key. The browser asks them itself: they allow each address only so
 * many searches, and through our server everyone would share one allowance. They are sent the title
 * and nothing else about the person. Letterboxd and Goodreads are not read, as they don't allow it.
 * Spotify's search is not used: it limits the apps that may, and who may use them.
 */
const WIKIPEDIA = "https://en.wikipedia.org/w/api.php";
const OPEN_LIBRARY = "https://openlibrary.org/search.json";
const APPLE = "https://itunes.apple.com/search";
const SPOTIFY = "https://open.spotify.com/oembed";
const MOST = 5;
/** The longest that anyone waits for a picture. */
const PATIENCE = 8000;
const PAUSE_BEFORE_RETRY = 1500;

/** The same places as the server takes a picture from, in backend/app/features/board/models.py. */
const PICTURE =
  /^https:\/\/((upload|thumb)\.wikimedia\.org\/wikipedia|covers\.openlibrary\.org\/b\/id|is\d-ssl\.mzstatic\.com\/image\/thumb|(image-cdn-[a-z]+\.spotifycdn\.com|i\.scdn\.co)\/image)\/[\w%.,()!'~+/-]+$/;

const known = new Map<string, Cover[]>();
/** For tests. */
export const forgetCovers = () => known.clear();

/** Never fails: without an answer, something goes up with its name alone. */
export async function findCovers(kind: Kind, title: string): Promise<Cover[]> {
  if (kind === "outing" || title.length < 2) return [];
  const key = `${kind} ${plain(title)}`;
  const before = known.get(key);
  if (before) return before;
  const find = { film: findFilms, book: findBooks, music: findMusic }[kind];
  const late = new AbortController();
  const timer = setTimeout(() => late.abort(), PATIENCE);
  try {
    const found = await find(title, late.signal).catch(async (error: unknown) => {
      if (late.signal.aborted) throw error;
      await new Promise((resolve) => setTimeout(resolve, PAUSE_BEFORE_RETRY));
      return find(title, late.signal);
    });
    known.set(key, found);
    return found;
  } catch {
    return [];
  } finally {
    clearTimeout(timer);
  }
}

/** The first by exactly this name is most likely the one. */
export const byName = <T extends About>(covers: T[], title: string) =>
  covers.find((one) => plain(one.title) === plain(title));

/** Without capitals and punctuation, in any script. */
const plain = (title: string) =>
  title
    .toLowerCase()
    .replace(/[^\p{L}\p{M}\p{N}]+/gu, " ")
    .trim();

async function ask<T>(url: string, asked: Record<string, string>, signal: AbortSignal): Promise<T> {
  // Not told which page asks, nor who.
  const answer = await fetch(`${url}?${new URLSearchParams(asked)}`, {
    signal,
    credentials: "omit",
    referrerPolicy: "no-referrer",
  });
  if (!answer.ok) throw new Error(String(answer.status));
  return (await answer.json()) as T;
}

interface Page {
  title: string;
  index: number;
  description?: string;
  thumbnail?: { source: string };
}

const findFilms = (title: string, signal: AbortSignal) => onWikipedia(`${title} film`, isFilm, signal);

async function findBooks(title: string, signal: AbortSignal): Promise<About[]> {
  const words = title.replaceAll('"', " ");
  const known = await onWikipedia(`intitle:"${words}" (novel OR book)`, isBook, signal).catch(() => []);
  if (byName(known, title)?.picture) return known;
  const more = await onOpenLibrary(title, signal);
  return [...known, ...more].slice(0, MOST * 2);
}

async function onWikipedia(
  search: string,
  isOne: (page: Page) => boolean,
  signal: AbortSignal,
): Promise<About[]> {
  const { query } = await ask<{ query?: { pages: Record<string, Page> } }>(
    WIKIPEDIA,
    {
      action: "query",
      format: "json",
      origin: "*",
      generator: "search",
      gsrsearch: search,
      gsrlimit: "15",
      prop: "pageimages|description",
      piprop: "thumbnail",
      pithumbsize: "400",
      pilimit: "15",
      // Posters are not free to copy, so they are shown from Wikipedia and never kept here.
      pilicense: "any",
    },
    signal,
  );
  return Object.values(query?.pages ?? {})
    .sort((one, other) => one.index - other.index)
    .filter(isOne)
    .slice(0, MOST)
    .map(({ title: name, description = "", thumbnail }) => ({
      title: name.replace(/ \([^)]*(film|novel|book|collection|memoir|autobiography)\)$/, "").slice(0, 120),
      byline: / by ([^,(]+)/.exec(description)?.[1]?.trim().slice(0, 120) ?? null,
      year: Number(/\((\d{4})\b[^)]*\)$/.exec(name)?.[1] ?? /^\d{4}\b/.exec(description)?.[0]) || null,
      picture: pictureAt(thumbnail?.source.split("?")[0]),
    }));
}

/** "Challengers (film)", or "2015 film by Shoojit Sarcar". Not its music, nor who made it. */
function isFilm({ title, description = "" }: Page): boolean {
  if (/^List of |\((soundtrack|franchise|.*series|.*franchise|cancelled film)\)$/i.test(title)) return false;
  if (/ film\)$|\(film\)$/.test(title)) return true;
  return /\bfilm\b(?! (series|score|director|producer|actor|actress|critic|editor|festival|franchise|award|studio|company|industry))/i.test(
    description,
  );
}

/** "The Alchemist (novel)", or "2018 self-help book by James Clear". Not a whole series, nor a film. */
function isBook({ title, description = "" }: Page): boolean {
  if (/^List of |\([^)]*(series|film|character)[^)]*\)$/i.test(title) || /\b(series|film|awards?|publisher)\b/i.test(description)) return false;
  return /\b(novel|novella|book|memoir|autobiography|short stories|poems|poem|play|epic|essay)\b/i.test(`${title} ${description}`);
}

interface Book {
  title: string;
  author_name?: string[];
  first_publish_year?: number;
  cover_i?: number;
}

async function onOpenLibrary(title: string, signal: AbortSignal): Promise<About[]> {
  const fields = "title,author_name,first_publish_year,cover_i";
  const { docs } = await ask<{ docs: Book[] }>(OPEN_LIBRARY, { q: title, limit: String(MOST), fields }, signal);
  return docs.map((book) => ({
    title: book.title.slice(0, 120),
    byline: book.author_name?.slice(0, 2).join(", ").slice(0, 120) || null,
    year: book.first_publish_year ?? null,
    picture: book.cover_i ? pictureAt(`https://covers.openlibrary.org/b/id/${book.cover_i}-L.jpg`) : null,
  }));
}

const pictureAt = (address = "") => (address.length <= 500 && PICTURE.test(address) ? address : null);

interface Apple {
  trackName?: string;
  collectionName?: string;
  artistName?: string;
  releaseDate?: string;
  artworkUrl100?: string;
  trackViewUrl?: string;
  collectionViewUrl?: string;
}

const SONGS = 4;
const ALBUMS = 3;

/** Songs, then albums, by this name. Asked in India's store, where Hindi music is. */
async function findMusic(title: string, signal: AbortSignal): Promise<Cover[]> {
  const asked = (entity: string, limit: number) =>
    ask<{ results: Apple[] }>(APPLE, { term: title, media: "music", entity, limit: String(limit), country: "IN" }, signal);
  const [songs, albums] = await Promise.all([asked("song", SONGS), asked("album", ALBUMS)]);
  return [
    ...songs.results.map((one) => asMusic(one, "song")),
    ...albums.results.map((one) => asMusic(one, "album")),
  ].filter((one) => one.title);
}

function asMusic(one: Apple, what: "song" | "album"): Cover {
  const name = what === "song" ? one.trackName : one.collectionName;
  return {
    title: (name ?? "").slice(0, 120),
    byline: one.artistName?.slice(0, 120) || null,
    year: Number(one.releaseDate?.slice(0, 4)) || null,
    // The same picture, larger: it is shown big on a cover.
    picture: pictureAt(one.artworkUrl100?.replace(/\/\d+x\d+bb\.(jpg|png)$/, "/400x400bb.$1")),
    what,
    link: appleLink(what === "song" ? one.trackViewUrl : one.collectionViewUrl),
  };
}

/** Where to listen. Without Apple's tracking, and only an address on Apple Music. */
function appleLink(address = ""): string | null {
  try {
    const url = new URL(address);
    if (url.protocol !== "https:" || url.hostname !== "music.apple.com") return null;
    url.searchParams.delete("uo");
    return url.href.length <= 500 ? url.href : null;
  } catch {
    return null;
  }
}

/** The song or album that a pasted Spotify link is about. Null for any other link, or if it won't say. */
export async function readSpotify(link: URL): Promise<Cover | null> {
  const [what, id] = link.pathname.split("/").filter(Boolean);
  if (link.hostname !== "open.spotify.com" || (what !== "track" && what !== "album") || !id) return null;
  const late = new AbortController();
  const timer = setTimeout(() => late.abort(), PATIENCE);
  try {
    const clean = `https://open.spotify.com/${what}/${id}`;
    const said = await ask<{ title?: string; thumbnail_url?: string }>(SPOTIFY, { url: clean }, late.signal);
    if (!said.title) return null;
    return {
      title: said.title.slice(0, 120),
      byline: null,
      year: null,
      picture: pictureAt(said.thumbnail_url?.split("?")[0]),
      what: what === "track" ? "song" : "album",
      link: clean,
    };
  } catch {
    return null;
  } finally {
    clearTimeout(timer);
  }
}
