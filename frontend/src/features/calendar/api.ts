import { request } from "../../voice/http";

export interface CalendarLink {
  /** False when this server has no Google client. */
  is_available: boolean;
  is_connected: boolean;
  email: string | null;
}

export interface CalendarEvent {
  /** Empty when it has no name in Google. */
  title: string;
  start: string;
  /** For a whole day, the start of the day after. */
  end: string;
  all_day: boolean;
}

/** What is in your own calendar, for up to a week. */
export const listEvents = (start: Date, end: Date) =>
  request<CalendarEvent[]>(
    `/v1/calendar/events?${new URLSearchParams({ start: withZone(start), end: withZone(end) })}`,
  );

/** With this phone's offset, as a whole day begins at midnight here. */
function withZone(date: Date): string {
  const ahead = -date.getTimezoneOffset();
  const two = (part: number) => String(Math.floor(part)).padStart(2, "0");
  const local = new Date(date.getTime() + ahead * 60_000).toISOString().slice(0, 19);
  return `${local}${ahead < 0 ? "-" : "+"}${two(Math.abs(ahead) / 60)}:${two(Math.abs(ahead) % 60)}`;
}

export const getCalendar = () => request<CalendarLink>("/v1/calendar");
export const startConnecting = () =>
  request<{ url: string }>("/v1/calendar/connect", { method: "POST" });
export const disconnect = () => request<void>("/v1/calendar", { method: "DELETE" });
