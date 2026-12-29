/** Where the app is on this address: "/demo" for the demo anyone can open, and otherwise "". */
export const DEMO_BASE = "/demo";

export const baseOf = (pathname: string): string =>
  pathname === DEMO_BASE || pathname.startsWith(`${DEMO_BASE}/`) ? DEMO_BASE : "";

// Some of what uses it also runs where there is no page.
export const base = (): string => baseOf(globalThis.location?.pathname ?? "");
