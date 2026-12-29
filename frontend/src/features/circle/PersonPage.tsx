import { type FormEvent, useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import "../auth/auth.css";
import { AppNav } from "../../ui/AppNav";
import { Field } from "../../ui/Field";
import { HttpError } from "../../voice/http";
import { useWords } from "../../voice/words";
import type { Gender } from "../auth/api";
import { languageOf } from "../../voice/words/app";
import { LANGUAGES } from "../auth/SetupScreen";
import { useAuthWords } from "../auth/words";
import { LinkSection } from "../linking/LinkSection";
import {
  type AddedPerson,
  addPerson,
  changePerson,
  listPeople,
  type PersonDetails,
  removePerson,
  type Rhythm,
} from "./api";
import { useCircleWords } from "./words";

const RHYTHMS: Rhythm[] = ["daily", "weekly", "fortnightly", "monthly"];
const LONGEST_NAME = 40;

type Loaded = "loading" | "failed" | "missing" | AddedPerson;

/** Adds someone to your people, or changes them. The address says which. */
export function PersonPage() {
  const { id } = useParams();
  return id ? <EditPerson key={id} id={id} /> : <PersonForm />;
}

function EditPerson({ id }: { id: string }) {
  const words = useCircleWords();
  const [person, setPerson] = useState<Loaded>("loading");

  const load = useCallback(async () => {
    setPerson("loading");
    try {
      setPerson((await listPeople()).find((added) => added.id === id) ?? "missing");
    } catch {
      setPerson("failed");
    }
  }, [id]);

  useEffect(() => {
    void load();
  }, [load]);

  if (typeof person === "object") return <PersonForm person={person} />;
  return (
    <>
      <AppNav />
      <main className="screen screen--center">
        {person === "loading" && (
          <p className="note" role="status">
            {words.loading}
          </p>
        )}
        {person === "missing" && (
          <>
            <p role="alert">{words.notFound}</p>
            <Link to="/">{words.back}</Link>
          </>
        )}
        {person === "failed" && (
          <>
            <p role="alert">{words.loadFailed}</p>
            <button type="button" className="button button--main" onClick={() => void load()}>
              {words.tryAgain}
            </button>
          </>
        )}
      </main>
    </>
  );
}

function PersonForm({ person }: { person?: AddedPerson }) {
  const words = useCircleWords();
  const genders = useAuthWords();
  const { home, locale } = useWords();
  const navigate = useNavigate();
  const [query] = useSearchParams();
  const [details, setDetails] = useState<PersonDetails>(
    () => person ?? start(query.get("name") ?? "", languageOf(locale)),
  );
  const [isBusy, setIsBusy] = useState(false);
  const [isAsking, setIsAsking] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);

  const change = (changes: Partial<PersonDetails>) =>
    setDetails((before) => ({ ...before, ...changes }));

  const attempt = async (work: () => Promise<void>) => {
    setIsBusy(true);
    setProblem(null);
    try {
      await work();
    } catch (error) {
      setProblem((error instanceof HttpError && error.message) || words.failed);
      setIsBusy(false);
    }
  };

  const save = (event: FormEvent) => {
    event.preventDefault();
    const tidy = { ...details, phone: details.phone?.trim() || null };
    void attempt(async () => {
      if (person) {
        await changePerson(person.id, tidy);
        navigate("/");
      } else {
        const added = await addPerson(tidy);
        // The next step is to ask for a call, so the words for it are ready in the chat.
        navigate("/", { state: { draft: home.scheduleLine(added.nickname) } });
      }
    });
  };

  const remove = () =>
    person &&
    void attempt(async () => {
      await removePerson(person.id);
      navigate("/");
    });

  return (
    <>
      <AppNav />
      <main className="setup setup--short">
        <header className="setup__aside haze haze--day">
          <div className="stack settle">
            <h1 className="title">{person ? words.edit(person.nickname) : words.add}</h1>
            {!person && <p className="lede">{words.addBody}</p>}
          </div>
        </header>
        <form className="setup__form" onSubmit={save}>
          <fieldset className="setup__group">
            <legend className="setup__legend">
              {words.who}
            </legend>
            <Field label={words.nickname} note={words.nicknameNote}>
              <input
                required
                maxLength={LONGEST_NAME}
                autoComplete="off"
                value={details.nickname}
                onChange={(event) => change({ nickname: event.target.value })}
              />
            </Field>
            <Field label={words.language} note={words.languageNote}>
              <select
                value={details.language}
                onChange={(event) => change({ language: event.target.value })}
              >
                {Object.entries(LANGUAGES).map(([code, name]) => (
                  <option key={code} value={code}>
                    {name}
                  </option>
                ))}
              </select>
            </Field>
            <Field label={words.gender} note={words.genderNote}>
              <select
                value={details.gender ?? ""}
                onChange={(event) =>
                  change({ gender: (event.target.value || null) as Gender | null })
                }
              >
                <option value="">{genders.notSaid}</option>
                <option value="Female">{genders.female}</option>
                <option value="Male">{genders.male}</option>
              </select>
            </Field>
          </fieldset>

          <fieldset className="setup__group">
            <legend className="setup__legend">
              {words.reach}
            </legend>
            <Field label={words.how}>
              <select
                value={details.has_whatsapp ? "whatsapp" : "basic"}
                onChange={(event) => change({ has_whatsapp: event.target.value === "whatsapp" })}
              >
                <option value="whatsapp">{words.whatsapp}</option>
                <option value="basic">{words.basic}</option>
              </select>
            </Field>
            <Field label={words.phone} note={words.phoneNote}>
              <input
                type="tel"
                autoComplete="off"
                placeholder="+91 98765 43210"
                value={details.phone ?? ""}
                onChange={(event) => change({ phone: event.target.value })}
              />
            </Field>
          </fieldset>

          <fieldset className="setup__group">
            <legend className="setup__legend">
              {words.often}
            </legend>
            <Field label={words.rhythm} note={words.rhythmNote}>
              <select
                value={details.rhythm}
                onChange={(event) => change({ rhythm: event.target.value as Rhythm })}
              >
                {RHYTHMS.map((rhythm) => (
                  <option key={rhythm} value={rhythm}>
                    {words.rhythms[rhythm]}
                  </option>
                ))}
              </select>
            </Field>
          </fieldset>

          {person && <LinkSection personId={person.id} name={person.nickname} />}

          <div className="setup__actions">
            {problem && (
              <p className="note note--problem" role="alert">
                {problem}
              </p>
            )}
            <button type="submit" className="button button--main" disabled={isBusy}>
              {person ? words.save : words.saveNew}
            </button>
            <button
              type="button"
              className="button button--quiet"
              disabled={isBusy}
              onClick={() => navigate("/")}
            >
              {words.cancel}
            </button>
            {person && !isAsking && (
              <button
                type="button"
                className="setup__remove"
                disabled={isBusy}
                onClick={() => setIsAsking(true)}
              >
                {words.remove(person.nickname)}
              </button>
            )}
            {person && isAsking && (
              <div className="stack" role="group" aria-label={words.remove(person.nickname)}>
                <p>{words.removeSure(person.nickname)}</p>
                <button
                  type="button"
                  className="button button--quiet setup__danger"
                  disabled={isBusy}
                  onClick={remove}
                >
                  {words.removeYes}
                </button>
                <button
                  type="button"
                  className="button button--plain"
                  disabled={isBusy}
                  onClick={() => setIsAsking(false)}
                >
                  {words.removeNo}
                </button>
              </div>
            )}
          </div>
        </form>
      </main>
    </>
  );
}

const start = (nickname: string, locale: string): PersonDetails => ({
  nickname: nickname.slice(0, LONGEST_NAME),
  language: locale in LANGUAGES ? locale : "en-IN",
  gender: null,
  phone: null,
  has_whatsapp: true,
  rhythm: "weekly",
});
