import { useState, type CSSProperties } from "react";
import { Doodle, type DoodleKind } from "../../ui/Doodle";
import "./auth.css";
import { DEMO_PEOPLE } from "./session";
import { useAuthWords } from "./words";

/** The little things on the scrapbook page, each with its own picture and lean. */
const LITTLE: { doodle: DoodleKind; tilt: number }[] = [
  { doodle: "sun", tilt: -2 },
  { doodle: "cake", tilt: 1.5 },
  { doodle: "phone", tilt: -1 },
  { doodle: "plate", tilt: 2 },
];

interface Props {
  isDemo: boolean;
  hasFailed: boolean;
  onSignIn: (person?: string) => Promise<void>;
}

export function SignInScreen({ isDemo, hasFailed, onSignIn }: Props) {
  const words = useAuthWords();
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

  const problem = (failedNow || hasFailed) && !isBusy && (
    <p className="note note--problem" role="alert">
      {words.signInFailed}
    </p>
  );

  return (
    <main className="sign-in welcome">
      <section className="hero">
        <span className="wordmark hero__brand">agara</span>
        <div className="hero__copy">
          <h1 className="display hero__title">{words.heroTitle}</h1>
          <p className="lede hero__body">{words.heroBody}</p>
          {problem}
          {/* On the first screen, so nobody has to scroll to begin. */}
          {isDemo ? (
            <a className="button button--warm button--inline hero__start" href="#sign-in">
              {words.getStarted}
            </a>
          ) : (
            <button
              type="button"
              className="button button--warm button--inline hero__start"
              disabled={isBusy}
              onClick={() => void signIn()}
            >
              {words.getStarted}
            </button>
          )}
        </div>
        <Noticeboard />
      </section>

      <section className="little" aria-labelledby="little-title">
        <h2 id="little-title" className="title little__title">
          {words.littleTitle}
        </h2>
        <p className="lede little__body">{words.littleBody}</p>
        <ul className="little__frames">
          {words.little.map((thing, index) => {
            const { doodle, tilt } = LITTLE[index % LITTLE.length]!;
            return (
              <li key={thing} className="frame" style={{ "--tilt": `${tilt}deg` } as CSSProperties}>
                <span className="frame__tape" aria-hidden="true" />
                <span className="frame__picture">
                  <Doodle kind={doodle} />
                </span>
                <p className="frame__label">{thing}</p>
              </li>
            );
          })}
        </ul>
      </section>

      <section id="sign-in" className="start">
        <div className="start__body">
          <p className="lede">{words.welcomeBody}</p>
          {isDemo ? (
            <>
              <ul className="start__who">
                {DEMO_PEOPLE.map((person) => (
                  <li key={person.id}>
                    <button
                      type="button"
                      className="person"
                      disabled={isBusy}
                      onClick={() => void signIn(person.id)}
                    >
                      <span className="person__name" aria-hidden="true">
                        {person.name}
                      </span>
                      <span className="person__action">{words.tryAs(person.name)}</span>
                      <span className="person__arrow" aria-hidden="true">
                        →
                      </span>
                    </button>
                  </li>
                ))}
              </ul>
              <p className="note">{words.demoNote}</p>
            </>
          ) : (
            <button
              type="button"
              className="button button--main button--inline"
              disabled={isBusy}
              onClick={() => void signIn()}
            >
              {words.google}
            </button>
          )}
        </div>
      </section>
    </main>
  );
}

/** A cork board with the kind of notes a family leaves for each other. Only an example. */
function Noticeboard() {
  const { boardTitle, board } = useAuthWords();
  return (
    <section className="board" aria-label={boardTitle}>
      <div className="pinned pinned--yellow" style={{ "--tilt": "-3deg" } as CSSProperties}>
        <span className="pin" aria-hidden="true" />
        <p className="pinned__hand">{board.call}</p>
      </div>
      <div className="pinned pinned--rose" style={{ "--tilt": "2deg" } as CSSProperties}>
        <span className="pin" aria-hidden="true" />
        <Doodle kind="cake" className="pinned__doodle" />
        <p className="pinned__title">{board.birthday}</p>
        <p className="pinned__hand">{board.birthdayWhen}</p>
      </div>
      <div className="pinned pinned--paper pinned--calendar" style={{ "--tilt": "1deg" } as CSSProperties}>
        <span className="pin" aria-hidden="true" />
        <p className="pinned__month">{board.dinnerDay}</p>
        <p className="pinned__day">{board.dinnerTime}</p>
        <p className="pinned__title">{board.dinner}</p>
      </div>
      <div className="pinned pinned--sage" style={{ "--tilt": "-1.5deg" } as CSSProperties}>
        <span className="pin" aria-hidden="true" />
        <p className="pinned__text">{board.mom}</p>
        <p className="pinned__hand">{board.momSign}</p>
      </div>
      <div className="pinned pinned--paper" style={{ "--tilt": "2.5deg" } as CSSProperties}>
        <span className="pin" aria-hidden="true" />
        <Doodle kind="house" className="pinned__doodle" />
        <p className="pinned__title">{board.plansTitle}</p>
        <ul className="pinned__list">
          {board.plans.map((plan) => (
            <li key={plan}>{plan}</li>
          ))}
        </ul>
      </div>
    </section>
  );
}
