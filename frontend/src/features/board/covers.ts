import type { About, Kind } from "./api";

/*
 * Finds a film or a book on Wikipedia with its poster or cover, and books that it doesn't have on
 * Open Library, which has far more of them and is slow. Both are free and need no key. The browser asks them itself: they allow each address only so many searches, and
 * through our server everyone would share one allowance. They are sent the title and nothing else
 * about the person. Letterboxd and Goodreads are not read, as they don't allow it.
 */
const WIKIPEDIA = "https://en.wikipedia.org/w/api.php";
const OPEN_LIBRARY = "https://openlibrary.org/search.json";
const MOST = 5;
/** The longest that anyone waits for a picture. */
const PATIENCE = 8000;
const PAUSE_BEFORE_RETRY = 1500;

/** The same places as the server takes a picture from, in backend/app/features/board/models.py. */
const PICTURE =
  /^https:\/\/((upload|thumb)\.wikimedia\.org\/wikipedia|covers\.openlibrary\.org\/b\/id)\/[\w%.,()!'~+/-]+$/;

const known = new Map<string, About[]>();
/** For tests. */
export const forgetCovers = () => known.clear();

/** Never fails: without an answer, something goes up with its name alone. */
export async function findCovers(kind: Kind, title: string): Promise<About[]> {
  if (kind === "outing" || title.length < 2) return [];
  const key = `${kind} ${plain(title)}`;
  const before = known.get(key);
  if (before) return before;
  const find = kind === "film" ? findFilms : findBooks;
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
export const byName = (covers: About[], title: string) =>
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
