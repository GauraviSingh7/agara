import { useState } from "react";
import "./auth.css";
import { useLinkWords } from "../linking/words";
import { useDemoWords } from "../demo/words";
import { DEMO_BASE } from "../../voice/base";
import { DEMO_PEOPLE } from "./session";
import { useAuthWords } from "./words";

// Pick once per page load, including when React renders twice in Strict Mode.
function nextGarden() {
  const gardens = [
    { color: "honey", art: "/banyan.webp" },
    { color: "sky", art: "/elephant-bird.webp" },
    { color: "meadow", art: "/rotis.webp" },
  ] as const;
  try {
    const last = sessionStorage.getItem("agara-garden");
    const index = gardens.findIndex(item => item.color === last);
    const garden = gardens[(index + 1) % gardens.length]!;
    sessionStorage.setItem("agara-garden", garden.color);
    return garden;
  } catch {
    return gardens[0];
  }
}

const garden = nextGarden();

interface Props {
  isDemo: boolean;
  /** At /demo: one button starts it, and nobody chooses who to be. */
  isVisit?: boolean;
  /** Offer /demo too, next to signing in. */
  hasVisitorDemo?: boolean;
  hasFailed: boolean;
  /** They came from someone's invite, and see it once they are signed in. */
  isInvited?: boolean;
  onSignIn: (person?: string) => Promise<void>;
  /** They asked to be remembered, so Begin lets them back in. */
  onReturn?: () => Promise<void>;
}

export function SignInScreen({
  isDemo,
  isVisit = false,
  hasVisitorDemo = false,
  hasFailed,
  isInvited = false,
  onSignIn,
  onReturn,
}: Props) {
  const words = useAuthWords();
  const hero = words.heroes[garden.color];
  const demoWords = useDemoWords();
  const { signInFirst } = useLinkWords();
  const [isBusy, setIsBusy] = useState(false);
  const [failedNow, setFailedNow] = useState(false);

  const signIn = async (person?: string) => {
    setIsBusy(true);
    setFailedNow(false);
    try {
      await onSignIn(person);
    } catch {
      setFailedNow(true);
      setIsBusy(false);
    }
  };

  return (
    <main className="garden" data-garden={garden.color}>
      <img className="garden__art" src={garden.art} alt="" fetchPriority="high" />
      <div className="garden__brand">
        <svg aria-hidden="true" viewBox="0 0 32 32" width="30" height="30" fill="none"
          stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <path d="M16 28C14 24 2 19 2 11a7 7 0 0 1 14-1 7 7 0 0 1 14 1c0 8-12 13-14 17Z" />
          <path d="M16 27v-8c0-4 3-6 7-6 0 4-3 6-7 6Zm0 3c-4 0-7-3-7-7 4 0 7 2 7 7Z" />
        </svg>
        agara
      </div>
      <div className="garden__copy">
        <h1>{hero.title[0]} <br />{hero.title[1]}</h1>
        <p>{hero.body}</p>
        {isInvited && <p className="garden__note">{signInFirst}</p>}
        <div className="garden__actions">
          {onReturn ? (
            <>
              <button disabled={isBusy} onClick={() => void onReturn()}>{words.begin}</button>
              {/* Someone else on this phone signs in afresh. */}
              <button disabled={isBusy} onClick={() => void signIn()}>{words.google}</button>
            </>
          ) : isVisit ? (
            <>
              <button disabled={isBusy} onClick={() => void signIn()}>{demoWords.open}</button>
              {/* When a visit has ended by itself. Real accounts are outside the demo. */}
              <a href="/#sign-in">{words.google}</a>
            </>
          ) : isDemo ? DEMO_PEOPLE.map(person => (
            <button key={person.id} disabled={isBusy} onClick={() => void signIn(person.id)}>
              {words.tryAs(person.name)}
            </button>
          )) : (
            <button disabled={isBusy} onClick={() => void signIn()}>{words.google}</button>
          )}
          {hasVisitorDemo && (
            // Another copy of the app, so the browser opens it afresh.
            <a href={`${DEMO_BASE}/`}>{demoWords.open}</a>
          )}
        </div>
        {(failedNow || hasFailed) && !isBusy && <p role="alert">{words.signInFailed}</p>}
      </div>
      <footer className="garden__privacy">
        <a href="/privacy.html">{words.privacy}</a>
        <a href="/illustrations.html">{words.credits}</a>
      </footer>
    </main>
  );
}
