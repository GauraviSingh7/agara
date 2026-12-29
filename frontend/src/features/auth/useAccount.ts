import { useCallback, useEffect, useRef, useState } from "react";
import { HttpError, setSignedInHeaders, whenSignedOut } from "../../voice/http";
import { setOutboxOwner } from "../../voice/outbox";
import { getLogin, getMe, saveMe, type Me, type Setup } from "./api";
import { leaveDemo } from "../demo/visit";
import { openSession, type Session } from "./session";

export interface SignedIn {
  step: "signedIn";
  me: Me;
  save: (setup: Setup) => Promise<void>;
  signOut: () => Promise<void>;
  /** Sign out, but be remembered on this browser. Not in the demos. */
  stepAway?: () => void;
  /** Only in the public demo: be someone else in it, or start again. */
  be?: (person?: string) => Promise<void>;
}

export type AccountState =
  | { step: "opening" }
  | { step: "offline"; retry: () => void }
  | {
      step: "signedOut";
      isDemo: boolean;
      isVisit: boolean;
      hasVisitorDemo: boolean;
      hasFailed: boolean;
      signIn: (person?: string) => Promise<void>;
      /** For someone who is remembered: back in, without signing in again. */
      comeBack?: () => Promise<void>;
    }
  | SignedIn;

type Step =
  | { step: "opening" | "offline" }
  | { step: "signedOut"; hasFailed: boolean; isRemembered?: boolean }
  | { step: "signedIn"; me: Me };

export function useAccount(): AccountState {
  const [now, setNow] = useState<Step>({ step: "opening" });
  const session = useRef<Session | null>(null);
  const hasVisitorDemo = useRef(false);
  const [tries, setTries] = useState(0);

  const look = useCallback(async () => {
    const open = session.current;
    if (!open) return;
    try {
      if (!(await open.isSignedIn())) {
        open.away?.end();
        setNow({ step: "signedOut", hasFailed: open.hasFailed });
        return;
      }
      if (open.away?.is()) {
        setNow({ step: "signedOut", hasFailed: false, isRemembered: true });
        return;
      }
      const me = await getMe();
      setOutboxOwner(me.user_id);
      setNow({ step: "signedIn", me });
    } catch (error) {
      // A 401 has already gone to `whenSignedOut`.
      if (!(error instanceof HttpError && error.status === 401)) setNow({ step: "offline" });
    }
  }, []);

  useEffect(() => {
    let isGone = false;
    let stop = () => {};
    const open = async () => {
      setNow({ step: "opening" });
      try {
        const login = await getLogin();
        hasVisitorDemo.current = login.has_visitor_demo ?? false;
        const opened = await openSession(login);
        if (isGone) return;
        session.current = opened;
        setSignedInHeaders(opened.headers);
        whenSignedOut(() => {
          setNow({ step: "signedOut", hasFailed: true });
          void opened.signOut().catch(() => undefined);
        });
        stop = opened.onChange(() => void look());
        await look();
      } catch {
        if (!isGone) setNow({ step: "offline" });
      }
    };
    void open();
    return () => {
      isGone = true;
      stop();
    };
  }, [look, tries]);

  switch (now.step) {
    case "opening":
      return { step: "opening" };
    case "offline":
      return { step: "offline", retry: () => setTries((count) => count + 1) };
    case "signedOut":
      return {
        ...now,
        step: "signedOut",
        isDemo: session.current?.isDemo ?? false,
        isVisit: session.current?.isVisit ?? false,
        hasVisitorDemo: hasVisitorDemo.current,
        signIn: async (person) => {
          await session.current?.signIn(person);
          // With Google the page is already leaving, and comes back signed in.
          if (session.current?.isDemo) await look();
        },
        comeBack: now.isRemembered
          ? async () => {
              session.current?.away?.end();
              await look();
            }
          : undefined,
      };
    case "signedIn":
      return {
        ...now,
        step: "signedIn",
        save: async (setup) => setNow({ step: "signedIn", me: await saveMe(setup) }),
        signOut: async () => {
          await session.current?.signOut();
          // Out of the demo altogether: the real first page, where Google is offered too.
          if (session.current?.isVisit) leaveDemo();
          else setNow({ step: "signedOut", hasFailed: false });
        },
        stepAway: session.current?.away && (() => {
          session.current?.away?.start();
          setNow({ step: "signedOut", hasFailed: false, isRemembered: true });
        }),
        be: session.current?.isVisit
          ? async (person) => {
              await session.current?.signIn(person);
              await look();
            }
          : undefined,
      };
  }
}
