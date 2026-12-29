import { type Words, useWords, wordsFor } from ".";
import { pa } from "./pa";

/** A feature's own words, in each language the app is written in. */
export interface InEach<T> {
  en: T;
  hi: T;
  pa: T;
}

/**
 * The words of the whole app. The guest page has its own way to find them (guest/index.ts), so it
 * never downloads these and never shows a language that nobody has checked.
 */
export const appWordsFor = (language: string | undefined): Words =>
  language?.startsWith("pa") ? pa : wordsFor(language);

/** One feature's words in the language of the app, and English until a language has its own. */
export function useOwnWords<T>(words: InEach<T>): T {
  const { locale } = useWords();
  if (locale.startsWith("pa")) return words.pa;
  return locale.startsWith("hi") ? words.hi : words.en;
}
