import { render, screen, waitFor } from "@testing-library/react";
import { readFileSync } from "node:fs";
import { expect, test, vi } from "vitest";
import type { GuestThought } from "../src/features/guest/api";
import { GuestPage } from "../src/features/guest/GuestPage";
import { en } from "../src/voice/words/en";
import { LANGUAGES, loadGuestWords } from "../src/voice/words/guest";
import { json } from "./media";

const CODES = ["bn", "gu", "kn", "ml", "mr", "od", "pa", "ta", "te"];

const load = async (code: string) => (await LANGUAGES[code]!()).guest;

type Node = Record<string, unknown>;

/** Every line under `words`, by its dotted name. */
function lines(words: Node, prefix = ""): [string, unknown][] {
  return Object.entries(words).flatMap(([key, value]) =>
    typeof value === "object" ? lines(value as Node, `${prefix}${key}.`) : [[prefix + key, value]],
  );
}

const fill = (line: unknown, blanks: string[]) =>
  typeof line === "function" ? (line(...blanks) as string) : (line as string);

test("there is a file for every language but the two that already had one", () => {
  const others = Object.keys(en.languageNames)
    .map((code) => code.split("-")[0])
    .filter((code) => code !== "en" && code !== "hi");
  expect(others.sort()).toEqual(CODES);
});

test.each(CODES)("%s has every line, with no empty text and every blank used", async (code) => {
  const { words, isChecked } = await load(code);
  expect(isChecked).toBeTypeOf("boolean");
  const english = Object.fromEntries(
    Object.keys(words).map((section) => [section, en[section as keyof typeof en]]),
  );
  const theirs = new Map(lines(words as unknown as Node));
  expect([...theirs.keys()].sort()).toEqual(lines(english).map(([key]) => key).sort());

  for (const [key, line] of lines(english)) {
    const draft = theirs.get(key);
    expect(typeof draft, key).toBe(typeof line);
    // Blanks that would not turn up by chance.
    const blanks = ["⟨one⟩", "⟨two⟩"].slice(0, typeof line === "function" ? line.length : 0);
    const text = fill(draft, blanks);
    expect(text.trim(), key).not.toBe("");
    for (const blank of blanks) expect(text, key).toContain(blank);
  }
});

test.each(CODES)("%s is on the checking sheet as it is in the code", async (code) => {
  const sheet = readFileSync("../docs/translation-check.md", "utf8");
  const { words } = await load(code);
  for (const [key, line] of lines(words as unknown as Node)) {
    if (key === "locale") continue;
    const named: Record<string, string[]> = {
      "times.question": ["{name}", "{minutes}"],
      "times.at": ["{place}"],
    };
    const blanks = named[key] ?? ["{name}"];
    const text = fill(line, key === "thought.inLanguage" ? ["{language}"] : blanks);
    expect(sheet, `${code} ${key}: run npm run translation-sheet`).toContain(`| ${text} |`);
  }
});

test.each(CODES)("%s has dates the browser can write", async (code) => {
  const { words } = await load(code);
  expect(Intl.DateTimeFormat.supportedLocalesOf(words.locale)).toEqual([words.locale]);
});

test("an unchecked language is only shown with the switch", async () => {
  vi.stubEnv("DEV", false);
  vi.stubEnv("VITE_DRAFT_LANGUAGES", "");
  for (const code of CODES) {
    const { isChecked } = await load(code);
    expect((await loadGuestWords(`${code}-IN`)) === null).toBe(!isChecked);
  }
  vi.stubEnv("VITE_DRAFT_LANGUAGES", "true");
  expect((await loadGuestWords("ta-IN"))?.locale).toBe("ta-IN");
  expect((await loadGuestWords("od-IN"))?.locale).toBe("or-IN");
  vi.unstubAllEnvs();
});

test("English and Hindi have no file to load", async () => {
  expect(await loadGuestWords("en-IN")).toBeNull();
  expect(await loadGuestWords("hi")).toBeNull();
});

const thought = (language: string): GuestThought => ({
  from_name: "Om",
  from_photo_url: null,
  from_phone: "+919876543210",
  nickname: "Paati",
  listener_language: language,
  page_language: language,
  kind: "text",
  voice_url: null,
  duration_ms: null,
  photo_url: null,
  words: "I reached home",
  words_language: "en-IN",
  translation: "…",
  read_aloud_url: null,
  words_state: "ready",
  sent_at: "2026-12-26T10:00:00Z",
  replied: false,
  moment: null,
});

async function open(language: string) {
  vi.stubGlobal("fetch", async () => json(thought(language)));
  render(<GuestPage token="abc" firstLanguage="en" />);
}

test.each([
  ["ta-IN", "ta-IN"],
  ["ml-IN", "ml-IN"],
  ["od-IN", "or-IN"],
])("the page for %s is in that language, and says so to a screen reader", async (code, lang) => {
  const { words } = await load(code.slice(0, 2));
  await open(code);
  expect(await screen.findByRole("button", { name: words.guest.replyByVoice })).toBeTruthy();
  expect(screen.getByRole("link", { name: words.guest.call("Om") })).toBeTruthy();
  await waitFor(() => expect(document.documentElement.lang).toBe(lang));
  expect(screen.getByText("…").lang).toBe(lang);
});

test("without the switch she reads English, as before", async () => {
  vi.stubEnv("DEV", false);
  vi.stubEnv("VITE_DRAFT_LANGUAGES", "");
  await open("ta-IN");
  expect(await screen.findByRole("button", { name: "Reply by voice" })).toBeTruthy();
  // Time enough for the file to arrive, had it been going to be shown.
  await load("ta");
  expect(screen.getByRole("button", { name: "Reply by voice" })).toBeTruthy();
  expect(document.documentElement.lang).toBe("en-IN");
  vi.unstubAllEnvs();
});
