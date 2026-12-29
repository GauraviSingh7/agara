/** "Sunday, 27 December". The full date, as Hindi has one word for tomorrow and yesterday. */
export const dayOf = (start: string, locale: string): string =>
  new Intl.DateTimeFormat(locale, { weekday: "long", day: "numeric", month: "long" }).format(
    new Date(start),
  );

/** The part of the day where browsers have none, or one that nobody says: morning, noon, evening, night. */
const PARTS: Record<string, [string, string, string, string]> = {
  ml: ["രാവിലെ", "ഉച്ചയ്ക്ക്", "വൈകുന്നേരം", "രാത്രി"],
  or: ["ସକାଳ", "ଅପରାହ୍ନ", "ସନ୍ଧ୍ୟା", "ରାତି"],
  ta: ["காலை", "மதியம்", "மாலை", "இரவு"],
};
/** What follows the hour: "शाम 7:00 बजे", "संध्याकाळी ७:०० वा.". Most have nothing: "সন্ধ্যা ৭:০০". */
const OCLOCK: Record<string, string> = { hi: "बजे", pa: "ਵਜੇ", mr: "वा.", ta: "மணி" };

/** "7:00 pm" in English. In India's own languages the part of the day comes first, as it is said. */
export function clockOf(start: string, locale: string): string {
  const date = new Date(start);
  const clock: Intl.DateTimeFormatOptions = { hour: "numeric", minute: "2-digit" };
  const language = locale.slice(0, 2);
  if (language === "en") return new Intl.DateTimeFormat(locale, clock).format(date);
  // Always asked for with the part of the day, so that the browser writes the hour out of twelve.
  const parts = new Intl.DateTimeFormat(locale, { ...clock, hour12: true, dayPeriod: "short" }).formatToParts(date);
  const time = parts.filter((part) => part.type !== "dayPeriod").map((part) => part.value);
  const said = partOfDay(date, language) ?? parts.find((part) => part.type === "dayPeriod")?.value ?? "";
  // The browser has "evening" in Marathi, and "in the evening" ends in one more letter.
  const named = said && language === "mr" ? `${said}ी` : said;
  return `${named} ${time.join("").trim()} ${OCLOCK[language] ?? ""}`.trim();
}

function partOfDay(date: Date, language: string): string | undefined {
  const hour = date.getHours();
  return PARTS[language]?.[hour < 4 ? 3 : hour < 12 ? 0 : hour < 16 ? 1 : hour < 20 ? 2 : 3];
}

/** "Sunday", for something that is every week. */
export const weekdayOf = (start: string, locale: string): string =>
  new Intl.DateTimeFormat(locale, { weekday: "long" }).format(new Date(start));

/** "27 December", for something that is every year. */
export const dateOf = (start: string, locale: string): string =>
  new Intl.DateTimeFormat(locale, { day: "numeric", month: "long" }).format(new Date(start));

export const whenOf = (start: string, locale: string): string =>
  `${dayOf(start, locale)}, ${clockOf(start, locale)}`;
