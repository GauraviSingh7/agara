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

/** Where something rests on the board, as a share of it, with its width in vw and its lean. */
interface Place {
  x: number;
  y: number;
  w: number;
  tilt: number;
}

const placed = ({ x, y, w, tilt }: Place) =>
  ({ "--x": `${x}%`, "--y": `${y}%`, "--w": `${w}vw`, "--tilt": `${tilt}deg` }) as CSSProperties;

/** Free photos from Unsplash (see public/photos/CREDITS.md), pinned round the title. */
const PHOTOS: (Place & { src: string; width: number; height: number })[] = [
  { src: "/photos/mother-and-daughter.jpg", width: 520, height: 327, x: 13, y: 21, w: 15, tilt: -6 },
  { src: "/photos/family-red-wall.jpg", width: 520, height: 347, x: 14, y: 79, w: 16, tilt: 4 },
  { src: "/photos/family-hug.jpg", width: 520, height: 347, x: 86, y: 82, w: 15, tilt: -4 },
  { src: "/photos/grandmother-and-grandchild.jpg", width: 520, height: 779, x: 88, y: 27, w: 10, tilt: 5 },
  { src: "/photos/grandmother-reading.jpg", width: 520, height: 923, x: 76, y: 15, w: 7, tilt: 3 },
  { src: "/photos/grandmother-sari.jpg", width: 520, height: 347, x: 25, y: 11, w: 9, tilt: -3 },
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
      <section className="hero" aria-label={words.boardTitle}>
        <span className="wordmark hero__brand">agara</span>
        <div className="hero__copy">
          <h1 className="display hero__title">
            {words.heroTitleParts.map(([text, tone], index) =>
              tone ? (
                <span key={index} className="hero__mark" data-tone={tone}>
                  {text}
                </span>
              ) : (
                text
              ),
            )}
          </h1>
          <p className="lede hero__body">{words.heroBody}</p>
          {problem}
          {/* Right under the title, so nobody has to scroll to begin. */}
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
        {PHOTOS.map((photo, index) => (
          <figure key={photo.src} className="polaroid pinned-at" style={placed(photo)}>
            <span className="polaroid__tape" aria-hidden="true" />
            <img src={photo.src} alt="" width={photo.width} height={photo.height} />
            <figcaption className="polaroid__caption">{words.photoCaptions[index]}</figcaption>
          </figure>
        ))}
        <Notes />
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

/** The kind of notes a family leaves for each other, pinned round the title. Only an example. */
function Notes() {
  const { board } = useAuthWords();
  return (
    <>
      <div className="pinned pinned--yellow pinned-at" style={placed({ x: 16, y: 49, w: 11, tilt: -4 })}>
        <span className="pin" aria-hidden="true" />
        <p className="pinned__hand">{board.call}</p>
      </div>
      <div className="pinned pinned--rose pinned-at" style={placed({ x: 80, y: 55, w: 11, tilt: 3 })}>
        <span className="pin" aria-hidden="true" />
        <Doodle kind="cake" className="pinned__doodle" />
        <p className="pinned__title">{board.birthday}</p>
        <p className="pinned__hand">{board.birthdayWhen}</p>
      </div>
      <div className="pinned pinned--paper pinned--calendar pinned-at" style={placed({ x: 54, y: 86, w: 9, tilt: 2 })}>
        <span className="pin" aria-hidden="true" />
        <p className="pinned__month">{board.dinnerDay}</p>
        <p className="pinned__day">{board.dinnerTime}</p>
        <p className="pinned__title">{board.dinner}</p>
      </div>
      <div className="pinned pinned--sage pinned-at" style={placed({ x: 39, y: 86, w: 12, tilt: -2 })}>
        <span className="pin" aria-hidden="true" />
        <p className="pinned__text">{board.mom}</p>
        <p className="pinned__hand">{board.momSign}</p>
      </div>
      <div className="pinned pinned--blue pinned-at" style={placed({ x: 93, y: 58, w: 8, tilt: -3 })}>
        <span className="pin" aria-hidden="true" />
        <p className="pinned__hand">{board.nani}</p>
      </div>
      <span className="sticker pinned-at" style={placed({ x: 27, y: 66, w: 4, tilt: -10 })} aria-hidden="true">
        <Doodle kind="heart" />
      </span>
      <span className="sticker pinned-at" style={placed({ x: 73, y: 73, w: 4, tilt: 8 })} aria-hidden="true">
        <Doodle kind="sun" />
      </span>
      <div className="pinned pinned--paper pinned-at" style={placed({ x: 69, y: 86, w: 11, tilt: 2.5 })}>
        <span className="pin" aria-hidden="true" />
        <Doodle kind="house" className="pinned__doodle" />
        <p className="pinned__title">{board.plansTitle}</p>
        <ul className="pinned__list">
          {board.plans.map((plan) => (
            <li key={plan}>{plan}</li>
          ))}
        </ul>
      </div>
    </>
  );
}
