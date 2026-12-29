import { useEffect, useId, useState } from "react";
import "./nearby.css";
import { HttpError } from "../../voice/http";
import { clockOf, dateOf } from "../../voice/when";
import { useWords } from "../../voice/words";
import { getNearby, type NearbyState, stopPress, switchOff } from "./api";
import { Press } from "./Press";
import { SwitchOn } from "./SwitchOn";
import { useNearbyWords } from "./words";

/** "Up for a plan?" with one person. Closed until asked for, so nothing is fetched or said before. */
export function Nearby({ personId, name }: { personId: string; name: string }) {
  const words = useNearbyWords();
  const [isOpen, setIsOpen] = useState(false);
  const panel = useId();
  return (
    <div className="nearby">
      <button
        type="button"
        className="button button--plain button--inline"
        aria-expanded={isOpen}
        aria-controls={panel}
        onClick={() => setIsOpen(!isOpen)}
      >
        <span className="nearby__chevron" aria-hidden="true" />
        {words.open}
      </button>
      <div id={panel}>{isOpen && <Panel personId={personId} name={name} />}</div>
    </div>
  );
}

/** Does one thing with the server, then shows how it stands now. */
export type Act = (work: () => Promise<unknown>) => Promise<void>;

function Panel({ personId, name }: { personId: string; name: string }) {
  const words = useNearbyWords();
  const { locale, chat } = useWords();
  const [state, setState] = useState<NearbyState | null>(null);
  const [answer, setAnswer] = useState<boolean | null>(null);
  const [isBusy, setIsBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);

  const failed = (error: unknown) =>
    setProblem((error instanceof HttpError && error.message) || chat.failed);

  useEffect(() => {
    getNearby(personId).then(setState, failed);
  }, [personId]);

  const act: Act = async (work) => {
    setIsBusy(true);
    setProblem(null);
    try {
      await work();
      setState(await getNearby(personId));
    } catch (error) {
      failed(error);
    } finally {
      setIsBusy(false);
    }
  };

  return (
    <div className="card stack nearby__panel">
      {state && !state.on && (
        <SwitchOn personId={personId} name={name} isBusy={isBusy} act={act} />
      )}
      {state?.on && (
        <>
          {answer !== null && <p role="status">{answer ? words.matched : words.notMatched}</p>}
          {state.pressed_until && (
            <>
              <p>{words.pressed(clockOf(state.pressed_until, locale))}</p>
              <button
                type="button"
                className="button button--quiet"
                disabled={isBusy}
                onClick={() =>
                  void act(async () => {
                    await stopPress(personId);
                    setAnswer(null);
                  })
                }
              >
                {words.stop}
              </button>
            </>
          )}
          {state.can_press && !state.pressed_until && (
            <Press personId={personId} name={name} isBusy={isBusy} act={act} onAnswer={setAnswer} />
          )}
          {state.press_again_on && (
            // Midday, so that the day is the same one in every time zone.
            <p className="note">{words.again(dateOf(`${state.press_again_on}T12:00:00`, locale))}</p>
          )}
          <button
            type="button"
            className="button button--plain"
            disabled={isBusy}
            onClick={() =>
              void act(async () => {
                await switchOff(personId);
                setAnswer(null);
              })
            }
          >
            {words.switchOff}
          </button>
        </>
      )}
      {problem && (
        <p className="note note--problem" role="alert">
          {problem}
        </p>
      )}
    </div>
  );
}
