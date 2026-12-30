import type { Item, Kind } from "./api";

/** The address someone pasted, or null for a name they typed. Without https:// it still counts. */
export function pastedLink(text: string): URL | null {
  const said = text.trim();
  if (/\s/.test(said) || !/^(https?:\/\/|www\.|[\w-]+(\.[\w-]+)+\/)/i.test(said)) return null;
  try {
    const url = new URL(/^https?:\/\//i.test(said) ? said : `https://${said}`);
    url.protocol = "https:";
    return url;
  } catch {
    return null;
  }
}

/**
 * What a pasted link is probably about, read from the address alone. The page is never opened, as
 * these sites don't allow that. Only a guess: the person can change both.
 */
export function guessFrom(url: URL): { kind: Kind | null; title: string } {
  const host = url.hostname.replace(/^www\./, "");
  const parts = url.pathname.split("/").filter(Boolean);
  const on = (site: string) => host === site || host.endsWith(`.${site}`);
  const after = (name: string) => parts[parts.indexOf(name) + 1] ?? "";
  if (on("letterboxd.com")) {
    return { kind: "film", title: parts.includes("film") ? asTitle(after("film").replace(/-(19|20)\d\d$/, "")) : "" };
  }
  if (on("goodreads.com")) {
    return { kind: "book", title: parts.includes("show") ? asTitle(after("show").replace(/^\d+[-.]?/, "")) : "" };
  }
  if (on("imdb.com")) return { kind: "film", title: "" };
  // Spotify's title is read by its own oEmbed. Apple Music says it in the address.
  if (on("spotify.com")) return { kind: "music", title: "" };
  if (on("music.apple.com")) {
    return { kind: "music", title: parts.includes("album") ? asTitle(after("album").replace(/^\d+$/, "")) : "" };
  }
  if (on("district.in")) return { kind: "outing", title: "" };
  return { kind: null, title: "" };
}

function asTitle(slug: string): string {
  let words = slug;
  try {
    words = decodeURIComponent(slug);
  } catch {
    // Kept as it is.
  }
  return words
    .split(/[-_\s]+/)
    .filter(Boolean)
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(" ")
    .slice(0, 120);
}

/** Where to read more: the link that was pasted, or a search on the site people use for it. */
export function whereToLook({ kind, title, link }: Item): { href: string; site: string } {
  if (link) return { href: link, site: new URL(link).hostname.replace(/^www\./, "") };
  const asked = encodeURIComponent(title);
  if (kind === "film") return { href: `https://letterboxd.com/search/films/${asked}/`, site: "Letterboxd" };
  if (kind === "book") return { href: `https://www.goodreads.com/search?q=${asked}`, site: "Goodreads" };
  if (kind === "music") return { href: `https://open.spotify.com/search/${asked}`, site: "Spotify" };
  return { href: "https://www.district.in/", site: "District" };
}
