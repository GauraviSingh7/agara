/** "Sunday, 27 December". The full date, as Hindi has one word for tomorrow and yesterday. */
export const dayOf = (start: string, locale: string): string =>
  new Intl.DateTimeFormat(locale, { weekday: "long", day: "numeric", month: "long" }).format(
    new Date(start),
  );

/** What follows the hour where the part of the day comes first: "शाम 7:00 बजे", "ਸ਼ਾਮੀਂ 7:00 ਵਜੇ", "संध्याकाळी ७:०० वा.". */
// Bengali has nothing after it: "সন্ধ্যা ৭:০০".
const OCLOCK: Record<string, string> = { hi: "बजे", pa: "ਵਜੇ", mr: "वा.", bn: "" };

/** "7:00 pm", or the way the time is said in Hindi, Punjabi, Marathi and Bengali. */
export function clockOf(start: string, locale: string): string {
  const date = new Date(start);
  const clock: Intl.DateTimeFormatOptions = { hour: "numeric", minute: "2-digit" };
  const oclock = OCLOCK[locale.slice(0, 2)];
  if (oclock === undefined) return new Intl.DateTimeFormat(locale, clock).format(date);
  const parts = new Intl.DateTimeFormat(locale, { ...clock, dayPeriod: "short" }).formatToParts(date);
  const named = parts.find((part) => part.type === "dayPeriod")?.value ?? "";
  // The browser has "evening" in Marathi, and "in the evening" ends in one more letter.
  const partOfDay = named && locale.startsWith("mr") ? `${named}ी` : named;
  // Punjabi and Bengali are written "7:00 ਸ਼ਾਮੀਂ" by the browser, and said the other way round.
  const time = parts.filter((part) => part.type !== "dayPeriod").map((part) => part.value);
  return `${partOfDay} ${time.join("").trim()} ${oclock}`.trim();
}

/** "Sunday", for something that is every week. */
export const weekdayOf = (start: string, locale: string): string =>
  new Intl.DateTimeFormat(locale, { weekday: "long" }).format(new Date(start));

/** "27 December", for something that is every year. */
export const dateOf = (start: string, locale: string): string =>
  new Intl.DateTimeFormat(locale, { day: "numeric", month: "long" }).format(new Date(start));

export const whenOf = (start: string, locale: string): string =>
  `${dayOf(start, locale)}, ${clockOf(start, locale)}`;
