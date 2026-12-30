import { type FormEvent, useCallback, useEffect, useState } from "react";
import "../auth/auth.css";
import { AppNav } from "../../ui/AppNav";
import { Field } from "../../ui/Field";
import { HttpError } from "../../voice/http";
import { type AddedPerson, listPeople } from "../circle/api";
import { answerInvite, listLinks, lookAtInvite } from "./api";
import { useLinkWords } from "./words";
import "./linking.css";

const LONGEST_NAME = 40;

type Step =
  | { step: "opening" | "offline" }
  | { step: "refused"; why: string }
  | { step: "asked" | "done"; account: string; people: AddedPerson[] };

/** Opened from someone's invite, once you are signed in: who it is from, what it means, and your yes. */
export function LinkPage({ token, onClose }: { token: string; onClose: () => void }) {
  const words = useLinkWords();
  const [now, setNow] = useState<Step>({ step: "opening" });

  const look = useCallback(async () => {
    setNow({ step: "opening" });
    try {
      const { name } = await lookAtInvite(token);
      const [people, links] = await Promise.all([listPeople(), listLinks()]);
      const taken = new Set(
        links
          .filter((link) => link.state === "linked" || link.state === "waiting")
          .map((link) => link.person_id),
      );
      const free = people.filter((person) => !taken.has(person.id));
      setNow({ step: "asked", account: name, people: free });
    } catch (error) {
      const why = error instanceof HttpError && !error.isTemporary && error.message;
      setNow(why ? { step: "refused", why } : { step: "offline" });
    }
  }, [token]);

  useEffect(() => {
    void look();
  }, [look]);

  if (now.step === "asked") {
    return (
      <Asked
        token={token}
        account={now.account}
        people={now.people}
        onDone={() => setNow({ ...now, step: "done" })}
        onClose={onClose}
      />
    );
  }
  return (
    <>
    <AppNav />
    <main className="screen screen--center">
      {now.step === "opening" && (
        <p className="note" role="status">
          {words.opening}
        </p>
      )}
      {now.step === "offline" && (
        <>
          <p role="alert">{words.offline}</p>
          <button type="button" className="button button--main" onClick={() => void look()}>
            {words.tryAgain}
          </button>
        </>
      )}
      {now.step === "refused" && <p role="alert">{now.why}</p>}
      {now.step === "done" && (
        <>
          <h1 className="title">{words.doneTitle}</h1>
          <p role="status">{words.done(now.account)}</p>
        </>
      )}
      {now.step !== "opening" && (
        <button
          type="button"
          className={`button button--${now.step === "offline" ? "plain" : "main"}`}
          onClick={onClose}
        >
          {words.home}
        </button>
      )}
    </main>
    </>
  );
}

interface AskedProps {
  token: string;
  account: string;
  people: AddedPerson[];
  onDone: () => void;
  onClose: () => void;
}

function Asked({ token, account, people, onDone, onClose }: AskedProps) {
  const words = useLinkWords();
  const same = (name: string) => name.trim().toLowerCase() === account.trim().toLowerCase();
  const [personId, setPersonId] = useState(
    () => people.find((person) => same(person.nickname))?.id ?? "",
  );
  const [nickname, setNickname] = useState(account);
  const [isBusy, setIsBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);

  const accept = async (event: FormEvent) => {
    event.preventDefault();
    setIsBusy(true);
    setProblem(null);
    try {
      await answerInvite(token, personId ? { person_id: personId } : { nickname });
      onDone();
    } catch (error) {
      setProblem((error instanceof HttpError && error.message) || words.failed);
      setIsBusy(false);
    }
  };

  return (
    <>
    <AppNav />
    <main className="setup setup--short">
      <header className="setup__aside haze haze--day">
        <div className="stack settle">
          <h1 className="title">{words.asks(account)}</h1>
          <p className="lede">{words.onlyIfKnown(account)}</p>
        </div>
      </header>
      <form className="setup__form" onSubmit={(event) => void accept(event)}>
        <ul className="link-means">
          {words.means.map((line) => (
            <li key={line}>{line}</li>
          ))}
        </ul>
        {people.length > 0 && (
          <Field label={words.who(account)}>
            <select value={personId} onChange={(event) => setPersonId(event.target.value)}>
              <option value="">{words.someoneNew}</option>
              {people.map((person) => (
                <option key={person.id} value={person.id}>
                  {person.nickname}
                </option>
              ))}
            </select>
          </Field>
        )}
        {!personId && (
          <Field label={words.nickname} note={words.nicknameNote}>
            <input
              required
              maxLength={LONGEST_NAME}
              autoComplete="off"
              value={nickname}
              onChange={(event) => setNickname(event.target.value)}
            />
          </Field>
        )}
        <div className="setup__actions">
          {problem && (
            <p className="note note--problem" role="alert">
              {problem}
            </p>
          )}
          <button type="submit" className="button button--main" disabled={isBusy}>
            {words.accept}
          </button>
          <button
            type="button"
            className="button button--plain"
            disabled={isBusy}
            onClick={onClose}
          >
            {words.notNow}
          </button>
        </div>
      </form>
    </main>
    </>
  );
}
