/**
 * The invite someone opened. It is after the # of the address, which never reaches a server. It is
 * kept in this tab until it is answered, as signing in with Google leaves the page and comes back.
 */
import { base } from "../../voice/base";

const KEY = "agara-invite";

export function takeInvite(): string | null {
  const token = location.pathname === `${base()}/link` ? location.hash.slice(1) : "";
  if (token) {
    sessionStorage.setItem(KEY, token);
    // Out of the address bar, so it is not shared or kept in the history by accident.
    history.replaceState(history.state, "", `${base()}/link`);
  }
  return sessionStorage.getItem(KEY);
}

export const forgetInvite = () => sessionStorage.removeItem(KEY);
