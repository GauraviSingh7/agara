import { useRef, useState, type CSSProperties } from "react";
import { Artwork } from "../../ui/Artwork";
import { Tile, type TileKind } from "../../ui/Tile";
import { useScrollProgress } from "../../ui/useScrollProgress";
import "./auth.css";
import { useLinkWords } from "../linking/words";
import { useDemoWords } from "../demo/words";
import { DEMO_BASE } from "../../voice/base";
import { DEMO_PEOPLE } from "./session";
import { useAuthWords } from "./words";

/** The dashes down the left edge: where you are in the landing. */
const STEPS = 3;

interface Scattered {
  kind: TileKind;
  /** Where its middle rests, as a share of the stage, and its width in vw. */
  x: number;
  y: number;
  width: number;
  tilt: number;
  /** How far along its line it travels, relative to the others: nearer ones go further. */
  depth: number;
  /** On a narrow screen only these are shown, in their own places. */
  narrow?: { x: number; y: number; width: number };
}

/**
 * One picture in each of the eight places round the central image: the four corners, and the
 * middle of each side. The bottom one stands aside for the sign-in button. Sizes, tilts and nearness differ, and a few sit over the image's edge at rest,
 * so it reads as scattered while no part of the screen is bare or crowded. As soon as you scroll,
 * every one flies away from the middle, so none stays over the image.
 */
const TILES: Scattered[] = [
  { kind: "spiral", x: 14, y: 18, width: 11, tilt: -6, depth: 1.1, narrow: { x: 20, y: 14, width: 26 } },
  { kind: "haze", x: 52, y: 10, width: 14, tilt: 3, depth: 0.8 },
  { kind: "rings", x: 86, y: 17, width: 13, tilt: 5, depth: 1.25, narrow: { x: 76, y: 19, width: 28 } },
  { kind: "avatar", x: 15, y: 51, width: 13, tilt: -5, depth: 1 },
  { kind: "note", x: 84, y: 52, width: 12, tilt: 6, depth: 1.05 },
  { kind: "leaf", x: 10, y: 84, width: 9, tilt: -4, depth: 0.9, narrow: { x: 50, y: 8, width: 14 } },
  { kind: "envelope", x: 28, y: 88, width: 18, tilt: -3, depth: 0.95, narrow: { x: 30, y: 78, width: 44 } },
  { kind: "cover", x: 86, y: 82, width: 9, tilt: 7, depth: 1.2, narrow: { x: 80, y: 79, width: 20 } },
];

/** Which way a picture flies: straight away from the middle of the stage, through its own middle. */
const lineOf = (x: number, y: number) => ({
  x: Number(((x - 50) / 50).toFixed(3)),
  y: Number(((y - 50) / 50).toFixed(3)),
});

/** A thing on the stage that moves as you scroll, with what it needs to know to do so. */
interface Flyer {
  node: HTMLElement;
  kind: "tile" | "image" | "copy";
  /** Which way, and how far it goes: on a wide screen, and on a narrow one. */
  line: { dx: number; dy: number; depth: number; narrowDx: number; narrowDy: number };
}

const collectFlyers = (root: HTMLElement): Flyer[] =>
  [...root.querySelectorAll<HTMLElement>("[data-fly]")].map((node) => {
    const number = (name: string) => Number(node.dataset[name] ?? 0);
    return {
      node,
      kind: node.dataset.fly as Flyer["kind"],
      line: { dx: number("dx"), dy: number("dy"), depth: number("depth"), narrowDx: number("narrowDx"), narrowDy: number("narrowDy") },
    };
  });

/**
 * Sets where everything is for a given progress. Only transform and opacity change, which the graphics
 * chip does by itself, with no layout and no repainting. A picture flies away from the middle of the
 * screen along its own line, grows as it comes towards you, and fades as it goes.
 */
function fly(flyers: Flyer[], progress: number, isNarrow: boolean): void {
  for (const { node, kind, line } of flyers) {
    if (kind === "image") {
      node.style.scale = String(1 + progress * 0.04);
      node.style.opacity = String(1 - progress * 0.55);
    } else if (kind === "copy") {
      node.style.translate = `-50% calc(-50% - ${progress * 16}vh)`;
    } else {
      const reach = (isNarrow ? 40 : 62) * progress * line.depth;
      const dx = isNarrow ? line.narrowDx : line.dx;
      const dy = isNarrow ? line.narrowDy : line.dy;
      node.style.translate = `calc(-50% + ${(dx * reach).toFixed(3)}vw) calc(-50% + ${(dy * reach).toFixed(3)}vh)`;
      node.style.scale = String(1 + progress * line.depth * 0.45);
      node.style.opacity = String(1 - progress * 0.55);
    }
  }
}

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

  const flyers = useRef<Flyer[]>([]);
  const { ref, step } = useScrollProgress<HTMLElement>(STEPS, (progress, root) => {
    if (flyers.current.length === 0) flyers.current = collectFlyers(root);
    fly(flyers.current, progress, window.matchMedia?.("(max-width: 799px)").matches ?? false);
  });

  const hasProblem = (failedNow || hasFailed) && !isBusy;
  // Where the pictures end, under "Begin": the first screen only invites.
  const google = (
    <button
      type="button"
      className="button button--light button--inline"
      disabled={isBusy}
      onClick={() => void signIn()}
    >
      {words.google}
    </button>
  );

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

          {TILES.map(({ kind, x, y, width, tilt, depth, narrow }, index) => {
            const line = lineOf(x, y);
            const narrowLine = narrow && lineOf(narrow.x, narrow.y);
            return (
              <Tile
                key={kind}
                kind={kind}
                fly={{ dx: line.x, dy: line.y, depth, narrowDx: narrowLine?.x ?? line.x, narrowDy: narrowLine?.y ?? line.y }}
                className={`landing__tile${narrow ? " landing__tile--narrow" : ""}`}
                style={
                  {
                    "--x": `${x}%`,
                    "--y": `${y}%`,
                    "--width": `${width}vw`,
                    "--tilt": `${tilt}deg`,
                    "--delay": `${0.25 + index * 0.09}s`,
                    ...(narrow &&
                      narrowLine && {
                        "--narrow-x": `${narrow.x}%`,
                        "--narrow-y": `${narrow.y}%`,
                        "--narrow-width": `${narrow.width}vw`,
                      }),
                  } as CSSProperties
                }
              />
            );
          })}

          <div className="landing__image" data-fly="image">
            <Artwork hasTag={false} hasSun={false} />
          </div>
          <div className="landing__copy" data-fly="copy">
            <p className="landing__kicker" aria-hidden="true">
              Nº 01
            </p>
            <h1 className="landing__title">{words.welcome}</h1>
            {/* Only at the last step, once the pictures have flown out of its way. */}
            <p className="landing__problem" data-active={step === STEPS - 1 || undefined}>
              {words.problem}
            </p>
          </div>
          <div className="landing__foot">
            {isInvited && <p>{signInFirst}</p>}
            {onReturn ? (
              <button type="button" className="landing__cue" onClick={() => void onReturn()}>
                {words.begin} <span aria-hidden="true">→</span>
              </button>
            ) : (
              <a className="landing__cue" href="#sign-in">
                {words.begin} <span aria-hidden="true">↓</span>
              </a>
            )}
          </div>
        </div>
      </section>

      <section id="sign-in" className="start">
        <div className="start__body">
          <p className="lede">{words.welcomeBody}</p>
          {hasProblem && (
            <p className="note note--problem" role="alert">
              {words.signInFailed}
            </p>
          )}
          {isVisit ? (
            <>
              <button
                type="button"
                className="button button--light button--inline"
                disabled={isBusy}
                onClick={() => void signIn()}
              >
                {demoWords.open}
              </button>
              {/* When a visit has ended by itself. Real accounts are outside the demo. */}
              <a className="button button--light button--inline" href="/#sign-in">
                {words.google}
              </a>
            </>
          ) : isDemo ? (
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
            google
          )}
          {hasVisitorDemo && (
            <>
              {/* Another copy of the app, so the browser opens it afresh. */}
              <a className="button button--light button--inline" href={`${DEMO_BASE}/`}>
                {demoWords.open}
              </a>
              <p className="note">{demoWords.openNote}</p>
            </>
          )}
        </div>
      </section>
    </main>
  );
}
