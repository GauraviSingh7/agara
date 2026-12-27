import { useState } from "react";
import "./auth.css";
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
  hasFailed: boolean;
  onSignIn: (person?: string) => Promise<void>;
}

export function SignInScreen({ isDemo, hasFailed, onSignIn }: Props) {
  const words = useAuthWords();
  const hero = words.heroes[garden.color];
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
        <div className="garden__actions">
          {isDemo ? DEMO_PEOPLE.map(person => (
            <button key={person.id} disabled={isBusy} onClick={() => void signIn(person.id)}>
              {words.tryAs(person.name)}
            </button>
          )) : (
            <button disabled={isBusy} onClick={() => void signIn()}>{words.google}</button>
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
