import type { Words } from "../en";

/**
 * The words the page opened from WhatsApp can show, so that a new language needs only these and
 * not the whole app. A component on that page must not use a section that is not listed here.
 */
export type GuestWords = Pick<
  Words,
  | "locale"
  | "languageNames"
  | "letter"
  | "player"
  | "thought"
  | "recorder"
  | "times"
  | "guest"
>;

export interface GuestLanguage {
  /**
   * Set to true only after someone who speaks it has checked every line (docs/translation-check.md).
   * Until then people read English: the page asks to record a voice, so a wrong word matters.
   */
  isChecked: boolean;
  words: GuestWords;
}
