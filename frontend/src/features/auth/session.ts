/** Who is signed in on this phone: a Google account through Supabase, or a made-up person. */
import { visitSession } from "../demo/visit";
import type { Login } from "./api";

export interface Session {
  isDemo: boolean;
  /** A visit to the public demo, which needs no choosing of who to be. */
  isVisit?: boolean;
  /** They came back from Google without signing in. */
  hasFailed: boolean;
  isSignedIn: () => Promise<boolean>;
  /** Google opens in place of this page. `person` is only for the demo. */
  signIn: (person?: string) => Promise<void>;
  signOut: () => Promise<void>;
  /** For someone who signed out and asked to be remembered. Not in the demos. */
  away?: Away;
  headers: () => Promise<Record<string, string>>;
  /** Tells when someone signs in or out, also from another tab. Returns how to stop. */
  onChange: (told: () => void) => () => void;
}

/**
 * Signed out to look at, and still signed in underneath, so that Begin lets them back in without
 * Google. Kept on this browser until they come back, or sign in or out for real.
 */
export interface Away {
  is: () => boolean;
  start: () => void;
  end: () => void;
}

const AWAY_KEY = "agara-remembered";

const away: Away = {
  is: () => localStorage.getItem(AWAY_KEY) !== null,
  start: () => localStorage.setItem(AWAY_KEY, "yes"),
  end: () => localStorage.removeItem(AWAY_KEY),
};

export async function openSession(login: Login): Promise<Session> {
  if (login.is_visitor_demo) return visitSession();
  return login.is_demo ? demoSession() : supabaseSession(login);
}

export const DEMO_PEOPLE = [
  { id: "00000000-0000-4000-8000-000000000001", name: "Om" },
  { id: "00000000-0000-4000-8000-000000000002", name: "Riya" },
];

const DEMO_KEY = "agara-demo-user";

/** Kept per tab, so that Om and Riya can sit side by side. */
function demoSession(): Session {
  const person = () => sessionStorage.getItem(DEMO_KEY);
  return {
    isDemo: true,
    hasFailed: false,
    isSignedIn: async () => person() !== null,
    signIn: async (id) => sessionStorage.setItem(DEMO_KEY, id ?? DEMO_PEOPLE[0]!.id),
    signOut: async () => sessionStorage.removeItem(DEMO_KEY),
    headers: async (): Promise<Record<string, string>> => {
      const id = person();
      return id ? { "X-Demo-User": id } : {};
    },
    onChange: () => () => {},
  };
}

async function supabaseSession(login: Login): Promise<Session> {
  // Loaded only here, so the demo and guests never download it.
  const { createClient, isAuthRetryableFetchError } = await import("@supabase/supabase-js");
  const cameBack = new URLSearchParams(location.search);
  const { auth } = createClient(login.supabase_url, login.supabase_key, {
    auth: { flowType: "pkce" },
  });
  // Also finishes the sign-in, when Google has just sent them back here.
  const { error } = await auth.initialize();
  const hasFailed = cameBack.has("error") || (cameBack.has("code") && error !== null);
  if (cameBack.has("error") || cameBack.has("code")) {
    history.replaceState(null, "", location.pathname);
  }

  const current = async () => {
    const { data, error } = await auth.getSession();
    // Without internet nobody knows whether the login is still good, so they stay signed in.
    if (error && isAuthRetryableFetchError(error)) throw error;
    return data.session;
  };
  let known = (await current())?.user.id;

  return {
    isDemo: false,
    hasFailed,
    isSignedIn: async () => (await current()) !== null,
    away,
    signIn: async () => {
      // Whoever was remembered is not kept, or turning back at Google would let them in.
      if (away.is()) await auth.signOut({ scope: "local" });
      away.end();
      const { error } = await auth.signInWithOAuth({
        provider: "google",
        options: {
          redirectTo: `${location.origin}/`,
          // Families share phones, so Google always asks which account.
          queryParams: { prompt: "select_account" },
        },
      });
      if (error) throw error;
    },
    signOut: async () => {
      const { error } = await auth.signOut({ scope: "local" });
      if (error) throw error;
      away.end();
    },
    headers: async (): Promise<Record<string, string>> => {
      const session = await current();
      return session ? { Authorization: `Bearer ${session.access_token}` } : {};
    },
    onChange: (told) => {
      const { data } = auth.onAuthStateChange((_event, session) => {
        if (session?.user.id === known) return;
        known = session?.user.id;
        // Supabase is still busy inside this callback, and asking it anything would hang.
        setTimeout(told, 0);
      });
      // Leaving in one tab leaves in all of them, as signing out does.
      const inOtherTab = ({ key }: StorageEvent) => {
        if (key === AWAY_KEY) told();
      };
      window.addEventListener("storage", inOtherTab);
      return () => {
        data.subscription.unsubscribe();
        window.removeEventListener("storage", inOtherTab);
      };
    },
  };
}
