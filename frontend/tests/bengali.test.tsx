import { render, renderHook, screen } from "@testing-library/react";
import { type ReactNode } from "react";
import { MemoryRouter } from "react-router-dom";
import { expect, test } from "vitest";
import { useAlertWords } from "../src/features/alerts/words";
import { useAuthWords } from "../src/features/auth/words";
import { useBoardWords } from "../src/features/board/words";
import { useCalendarWords } from "../src/features/calendar/words";
import { useCircleWords } from "../src/features/circle/words";
import { useLinkWords } from "../src/features/linking/words";
import { useNearbyWords } from "../src/features/nearby/words";
import { useSuggestionWords } from "../src/features/suggestions/words";
import { ErrorBoundary } from "../src/ui/ErrorBoundary";
import { clockOf, whenOf } from "../src/voice/when";
import { useWords, WordsProvider, wordsFor } from "../src/voice/words";
import { appWordsFor } from "../src/voice/words/app";

const EVENING = "2026-12-27T13:30:00Z";

type Node = Record<string, unknown>;

/** Every line under `words`, by its dotted name. */
const lines = (words: Node, prefix = ""): [string, unknown][] =>
  Object.entries(words).flatMap(([key, value]) =>
    typeof value === "object" ? lines(value as Node, `${prefix}${key}.`) : [[prefix + key, value]],
  );

function wordsIn<T>(language: string, useOwn: () => T): Map<string, unknown> {
  const wrapper = ({ children }: { children: ReactNode }) => (
    <WordsProvider value={appWordsFor(language)}>{children}</WordsProvider>
  );
  return new Map(lines(renderHook(useOwn, { wrapper }).result.current as Node));
}

const SCREENS: [string, () => unknown][] = [
  ["voice, home and chat", useWords],
  ["account", useAuthWords],
  ["board", useBoardWords],
  ["calendar", useCalendarWords],
  ["people", useCircleWords],
  ["linking", useLinkWords],
  ["nearby", useNearbyWords],
  ["suggestions", useSuggestionWords],
  ["bell", useAlertWords],
];

// Names of products, and lines that are only a name with a number or a language's code.
const NOT_BENGALI = ["locale", "title", "importSource"];
// These take a list or a choice, and not words to fill in.
const OWN_BLANKS: Record<string, unknown[]> = {
  "home.greeting": ["evening", "⟨two⟩"],
  "home.minutesOn": [7, "meet"],
  importWithoutNumber: [["⟨one⟩"]],
  importAdded: [["⟨one⟩"]],
  ask: ["outing", "⟨two⟩", "⟨three⟩"],
};

test.each(SCREENS)("%s: every line is in Bengali, with every blank used", (_, useOwn) => {
  const english = wordsIn("en-IN", useOwn);
  const bengali = wordsIn("bn-IN", useOwn);
  expect([...bengali.keys()]).toEqual(expect.arrayContaining([...english.keys()]));
  for (const [key, line] of bengali) {
    if (typeof line !== "function") {
      if (!NOT_BENGALI.includes(key)) expect(line, key).toMatch(/[\u0980-\u09ff]/);
      continue;
    }
    const usual = ["⟨one⟩", "⟨two⟩"].slice(0, line.length);
    const own = OWN_BLANKS[key];
    // Asking for a place takes only a name, and asking from the board a kind and a title too.
    const blanks = own && own.length >= line.length && !(key === "ask" && line.length === 1) ? own : usual;
    const text = [line(...blanks)].flat().join(" ");
    expect(text, key).not.toMatch(/undefined|[\u0900-\u0963\u0966-\u097f\u0a00-\u0a7f]/);
    for (const blank of blanks.flat()) {
      if (typeof blank === "string" && blank.startsWith("⟨")) expect(text, key).toContain(blank);
    }
  }
});

test("the time is said as it is in Bengali, and the others stay as they were", () => {
  expect(clockOf(EVENING, "bn-IN")).toBe("সন্ধ্যা ৭:০০");
  expect(whenOf(EVENING, "bn-IN")).toMatch(/^রবিবার,? ২৭ ডিসেম্বর/u);
  expect(clockOf(EVENING, "pa-IN")).toMatch(/^ਸ਼ਾਮ\S* 7:00 ਵਜੇ$/u);
  expect(clockOf(EVENING, "hi-IN")).toBe("शाम 7:00 बजे");
  expect(clockOf(EVENING, "en-IN")).toMatch(/^7:00\spm$/i);
});

test("the guest page's own words stay out until somebody has checked them", () => {
  expect(wordsFor("bn-IN").locale).toBe("en-IN");
  expect(appWordsFor("bn").locale).toBe("bn-IN");
  expect(appWordsFor("bn-IN").locale).toBe("bn-IN");
  expect(appWordsFor("pa-IN").locale).toBe("pa-IN");
});

test("a page that breaks says so in Bengali", () => {
  document.documentElement.lang = "bn-IN";
  const Broken = () => {
    throw new Error("broken on purpose");
  };
  render(
    <MemoryRouter>
      <ErrorBoundary>
        <Broken />
      </ErrorBoundary>
    </MemoryRouter>,
  );
  expect(screen.getByRole("button", { name: "আবার খুলুন" })).toBeTruthy();
});
