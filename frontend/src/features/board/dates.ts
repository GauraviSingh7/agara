/**
 * "29 Dec", or with the year when it was not this year, in the language of the app. Empty when there is
 * no date to show, as from a server that does not send one yet: a date that cannot be read must never
 * take the whole page down with it.
 */
export function addedOn(iso: string | null | undefined, locale: string, now = new Date()): string {
  const date = new Date(iso ?? "");
  if (Number.isNaN(date.getTime())) return "";
  const isThisYear = date.getFullYear() === now.getFullYear();
  return new Intl.DateTimeFormat(locale, {
    day: "numeric",
    month: "short",
    ...(isThisYear ? {} : { year: "numeric" }),
  }).format(date);
}
