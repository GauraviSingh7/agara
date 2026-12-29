import { useEffect, useState } from "react";
import type { AlertWords } from "../../features/alerts/words";
import type { AuthWords } from "../../features/auth/words";
import type { BoardWords } from "../../features/board/words";
import type { CalendarWords } from "../../features/calendar/words";
import type { CircleWords } from "../../features/circle/words";
import type { LinkWords } from "../../features/linking/words";
import type { NearbyWords } from "../../features/nearby/words";
import type { SuggestionWords } from "../../features/suggestions/words";
import { type Words, useWords, wordsFor } from ".";
import { bn } from "./bn";
import { mr } from "./mr";
import { pa } from "./pa";

/** The words each feature keeps for itself. */
export interface OwnWords {
  alerts: AlertWords;
  auth: AuthWords;
  board: BoardWords;
  calendar: CalendarWords;
  circle: CircleWords;
  linking: LinkWords;
  nearby: NearbyWords;
  suggestions: SuggestionWords;
}

/** A feature's own words, in each language that comes with the app. */
export interface InEach<T> {
  en: T;
  hi: T;
  bn: T;
  mr: T;
  pa: T;
}

/** All of one language, in a file of its own that is fetched only for someone who reads it. */
export interface AppLanguage {
  words: Words;
  own: OwnWords;
}

type Load = () => Promise<{ language: AppLanguage }>;

export const FETCHED: Record<string, Load> = {
  gu: () => import("./app/gu"),
  kn: () => import("./app/kn"),
  ml: () => import("./app/ml"),
  od: () => import("./app/od"),
  ta: () => import("./app/ta"),
  te: () => import("./app/te"),
};

/** Those that the guest page can't use yet. */
const APP_ONLY: Record<string, Words> = { bn, mr, pa };
const fetched = new Map<string, AppLanguage>();
/** The code a person's language is kept by. Odia is "od" to Sarvam and "or" to browsers. */
export const languageOf = (locale: string): string => locale.replace(/^or\b/, "od");
const short = (language: string | undefined) => languageOf(language ?? "").slice(0, 2);

/**
 * The words of the whole app, and English for a language that is not here yet. The guest page has
 * its own way to find them (guest/index.ts), so it never downloads these and never shows a language
 * that nobody has checked.
 */
export const appWordsFor = (language: string | undefined): Words =>
  fetched.get(short(language))?.words ?? APP_ONLY[short(language)] ?? wordsFor(language);

/** Gets a language that does not come with the app. English stays if it can't be had. */
export async function fetchAppWords(language: string | undefined): Promise<void> {
  const code = short(language);
  const load = FETCHED[code];
  if (!load || fetched.has(code)) return;
  try {
    fetched.set(code, (await load()).language);
  } catch {
    // No internet, or an older page after an update.
  }
}

/** The app's words. Null only until the first language has come, and after that the last one stays. */
export function useAppWords(language: string | undefined): Words | null {
  const isHere = !(short(language) in FETCHED) || fetched.has(short(language));
  const [shown, setShown] = useState(() => (isHere ? language : null));
  useEffect(() => {
    let isCurrent = true;
    void fetchAppWords(language).then(() => {
      if (isCurrent) setShown(language);
    });
    return () => {
      isCurrent = false;
    };
  }, [language]);
  if (isHere) return appWordsFor(language);
  return shown === null ? null : appWordsFor(shown);
}

/** One feature's words in the language of the app, and English until a language has its own. */
export function useOwnWords<F extends keyof OwnWords>(feature: F, words: InEach<OwnWords[F]>): OwnWords[F] {
  const language = short(useWords().locale);
  const own = fetched.get(language)?.own[feature];
  return own ?? (language in words ? words[language as keyof InEach<unknown>] : words.en);
}
