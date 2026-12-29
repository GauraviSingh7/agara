/**
 * The bell opens the chat at one card: by `?message=` in the address when the chat is not open yet,
 * and by this event when it is.
 */
const OPEN = "agara:open-message";

export function openInChat(messageId: string): void {
  window.dispatchEvent(new CustomEvent(OPEN, { detail: messageId }));
}

/** The card asked for when the chat opened, once: the address loses it, so a reload opens it as usual. */
export function takeAsked(): string | null {
  const address = new URL(window.location.href);
  const asked = address.searchParams.get("message");
  if (asked) {
    address.searchParams.delete("message");
    history.replaceState(history.state, "", `${address.pathname}${address.search}${address.hash}`);
  }
  return asked;
}

export function onOpen(then: (messageId: string) => void): () => void {
  const heard = (event: Event) => then((event as CustomEvent<string>).detail);
  window.addEventListener(OPEN, heard);
  return () => window.removeEventListener(OPEN, heard);
}
