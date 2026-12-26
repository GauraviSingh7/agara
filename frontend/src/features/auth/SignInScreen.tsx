import { useState, type CSSProperties } from "react";
import { Artwork } from "../../ui/Artwork";
import { Tile, type TileKind } from "../../ui/Tile";
import { useScrollProgress } from "../../ui/useScrollProgress";
import "./auth.css";
import { DEMO_PEOPLE } from "./session";
import { useAuthWords } from "./words";

/** The dashes down the left edge: where you are in the landing. */
const STEPS = 3;

interface Scattered {
  kind: TileKind;
  /** Where its top-left corner rests, as a share of the stage. */
  left: number;
  top: number;
  /** Width in vw. */
  width: number;
  tilt: number;
  /** How far it travels up as you scroll, relative to the others. */
  speed: number;
  /** How far it drifts sideways, in vw. */
  drift: number;
}

const TILES: Scattered[] = [
  { kind: "spiral", left: 24, top: 7, width: 11, tilt: -6, speed: 0.55, drift: -2 },
  { kind: "rings", left: 77, top: 9, width: 14, tilt: 5, speed: 0.95, drift: 2 },
  { kind: "leaf", left: 66, top: 22, width: 9, tilt: -4, speed: 0.7, drift: 3 },
  { kind: "avatar", left: 7, top: 36, width: 14, tilt: -5, speed: 0.65, drift: -3 },
  { kind: "haze", left: 11, top: 62, width: 15, tilt: 4, speed: 0.85, drift: 2 },
  { kind: "note", left: 80, top: 42, width: 13, tilt: 6, speed: 0.5, drift: 3 },
  { kind: "cover", left: 75, top: 66, width: 8, tilt: 7, speed: 1.05, drift: -2 },
  { kind: "envelope", left: 33, top: 80, width: 17, tilt: -3, speed: 0.9, drift: 1 },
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

  const { ref, step } = useScrollProgress<HTMLElement>(STEPS);

  return (
    <main className="sign-in">
      <section ref={ref} className="landing">
        <div className="landing__stage haze haze--night">
          <span className="wordmark landing__brand">agara</span>
          <ol className="landing__steps" aria-hidden="true">
            {Array.from({ length: STEPS }, (_, index) => (
              <li key={index} data-active={index === step || undefined} />
            ))}
          </ol>

          {TILES.map(({ kind, left, top, width, tilt, speed, drift }, index) => (
            <Tile
              key={kind}
              kind={kind}
              className="landing__tile"
              style={
                {
                  left: `${left}%`,
                  top: `${top}%`,
                  width: `${width}vw`,
                  "--tilt": `${tilt}deg`,
                  "--speed": speed,
                  "--drift": drift,
                  "--delay": `${0.25 + index * 0.09}s`,
                } as CSSProperties
              }
            />
          ))}

          <div className="landing__image">
            <Artwork hasTag={false} hasSun={false} />
          </div>
          <div className="landing__copy">
            <p className="landing__kicker" aria-hidden="true">
              Nº 01
            </p>
            <h1 className="landing__title">{words.welcome}</h1>
          </div>
          <a className="landing__cue" href="#sign-in">
            {words.begin} <span aria-hidden="true">↓</span>
          </a>
        </div>
      </section>

      <section id="sign-in" className="start">
        <div className="start__body">
          <p className="lede">{words.welcomeBody}</p>
          {(failedNow || hasFailed) && !isBusy && (
            <p className="note note--problem" role="alert">
              {words.signInFailed}
            </p>
          )}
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
              className="button button--light button--inline"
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
