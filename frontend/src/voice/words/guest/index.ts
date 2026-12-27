import { useEffect, useState } from "react";
import { en, type Words } from "../en";
import { wordsFor } from "..";
import type { GuestLanguage, GuestWords } from "./types";

export type { GuestLanguage, GuestWords };

type Load = () => Promise<{ guest: GuestLanguage }>;

const odia: Load = () => import("./od");

/** Each language is a file of its own, fetched only for someone who reads it. */
export const LANGUAGES: Record<string, Load> = {
  bn: () => import("./bn"),
  gu: () => import("./gu"),
  kn: () => import("./kn"),
  ml: () => import("./ml"),
  mr: () => import("./mr"),
  od: odia,
  // Odia is "od" to Sarvam and "or" to browsers.
  or: odia,
  pa: () => import("./pa"),
  ta: () => import("./ta"),
  te: () => import("./te"),
};

/** Unchecked drafts are for trying out: in development, or in a build that asks for them. */
const showsDrafts = () =>
  import.meta.env.DEV || import.meta.env.VITE_DRAFT_LANGUAGES === "true";

/** Null when there is nothing to show in this language, or it could not be fetched. */
export async function loadGuestWords(language: string): Promise<Words | null> {
  const load = LANGUAGES[language.split("-")[0] ?? ""];
  if (!load) return null;
  try {
    const { guest } = await load();
    // English stays underneath for the app's other words, which this page never shows.
    return guest.isChecked || showsDrafts() ? { ...en, ...guest.words } : null;
  } catch {
    return null;
  }
}

/** The page's words: English or Hindi at once, and another language as soon as it has arrived. */
export function useGuestPageWords(language: string): Words {
  const [loaded, setLoaded] = useState<{ language: string; words: Words } | null>(null);
  useEffect(() => {
    let isCurrent = true;
    void loadGuestWords(language).then((words) => {
      if (words && isCurrent) setLoaded({ language, words });
    });
    return () => {
      isCurrent = false;
    };
  }, [language]);
  return loaded?.language === language ? loaded.words : wordsFor(language);
}
