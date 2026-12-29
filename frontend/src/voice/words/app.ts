import { type Words, useWords, wordsFor } from ".";
import { bn } from "./bn";
import { mr } from "./mr";
import { pa } from "./pa";

/** A feature's own words, in each language the app is written in. */
export interface InEach<T> {
  en: T;
  hi: T;
  mr: T;
  pa: T;
  bn: T;
}

/** Those that the guest page can't use yet. */
const APP_ONLY: Record<string, Words> = { mr, pa, bn };

/**
 * The words of the whole app. The guest page has its own way to find them (guest/index.ts), so it
 * never downloads these and never shows a language that nobody has checked.
 */
export const appWordsFor = (language: string | undefined): Words =>
  APP_ONLY[language?.slice(0, 2) ?? ""] ?? wordsFor(language);

/** One feature's words in the language of the app, and English until a language has its own. */
export function useOwnWords<T>(words: InEach<T>): T {
  const language = useWords().locale.slice(0, 2);
  return language === "hi" || language === "mr" || language === "pa" || language === "bn"
    ? words[language]
    : words.en;
}
