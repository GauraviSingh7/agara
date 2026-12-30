import { useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { AppNav } from "../../ui/AppNav";
import { useWords } from "../../voice/words";
import { languageOf } from "../../voice/words/app";
import { LANGUAGES } from "../auth/SetupScreen";
import { addContacts, connectContacts, heldContacts, type Contact, type Imported } from "./api";
import { useCircleWords } from "./words";

/** Ask Google once for your contacts. The browser comes back here with how it went. */
export async function startImport(): Promise<void> {
  const { url } = await connectContacts();
  window.location.assign(url);
}

/** The list from Google: tick who to add. Only they are kept, through the same checks as by hand. */
export function ImportContacts() {
  const words = useCircleWords();
  const locale = languageOf(useWords().locale);
  const [query] = useSearchParams();
  const status = query.get("contacts");
  const [contacts, setContacts] = useState<Contact[] | null>(null);
  const [chosen, setChosen] = useState<string[]>([]);
  // What each of them reads and hears, where it is not the app's own language.
  const [languages, setLanguages] = useState<Record<string, string>>({});
  const [find, setFind] = useState("");
  const [result, setResult] = useState<Imported | null>(null);
  const [isBusy, setIsBusy] = useState(false);
  const [hasFailed, setHasFailed] = useState(status === "failed");

  useEffect(() => {
    if (status !== "ready") return;
    heldContacts().then(
      (found) => setContacts(found.contacts),
      () => setHasFailed(true),
    );
  }, [status]);

  const shown = useMemo(
    () => (contacts ?? []).filter((c) => c.name.toLocaleLowerCase().includes(find.toLocaleLowerCase())),
    [contacts, find],
  );

  const again = async () => {
    setHasFailed(false);
    try {
      await startImport();
    } catch {
      setHasFailed(true);
    }
  };

  const add = async () => {
    setIsBusy(true);
    setHasFailed(false);
    try {
      setResult(await addContacts(chosen, locale, languages));
    } catch {
      setHasFailed(true);
    } finally {
      setIsBusy(false);
    }
  };

  const toggle = (id: string) =>
    setChosen((before) => (before.includes(id) ? before.filter((x) => x !== id) : [...before, id]));

  return (
    <>
      <AppNav />
      <main className="screen import">
        <h1 className="title">{words.importTitle}</h1>
        {hasFailed && (
          <p className="note note--problem" role="alert">
            {words.importFailed}
          </p>
        )}
        {result ? (
          <div className="stack" role="status">
            <p className="lede">{words.importAdded(result.added.map((person) => person.nickname))}</p>
            {result.without_number.length > 0 && (
              <p>{words.importWithoutNumber(result.without_number)}</p>
            )}
            {result.skipped.map(({ name, why }) => (
              <p key={name} className="note">
                {name}: {why}
              </p>
            ))}
            <Link to="/" className="button button--main button--inline">
              {words.importBack}
            </Link>
          </div>
        ) : status === "incomplete" || (status !== "ready" && !hasFailed) ? (
          <div className="stack">
            {status === "incomplete" && <p className="lede">{words.importIncomplete}</p>}
            <button type="button" className="button button--main button--inline" onClick={() => void again()}>
              {status === "incomplete" ? words.importAgain : words.importStart}
            </button>
          </div>
        ) : contacts === null ? (
          !hasFailed && (
            <p className="note" role="status">
              {words.importLoading}
            </p>
          )
        ) : contacts.length === 0 ? (
          <div className="stack">
            <p className="lede">{words.importGone}</p>
            <button type="button" className="button button--main button--inline" onClick={() => void again()}>
              {words.importStart}
            </button>
          </div>
        ) : (
          <div className="stack">
            <p className="note">{words.importBody}</p>
            <input
              type="search"
              className="import__find"
              aria-label={words.importFind}
              placeholder={words.importFind}
              value={find}
              onChange={(event) => setFind(event.target.value)}
            />
            <ul className="import__list">
              {shown.map((contact) => (
                <li key={contact.id}>
                  <label className="check import__item">
                    <input
                      type="checkbox"
                      checked={chosen.includes(contact.id)}
                      onChange={() => toggle(contact.id)}
                    />
                    <span>
                      <span className="import__name">{contact.name}</span>
                      <span className="note import__phone">{contact.phone ?? words.importNoNumber}</span>
                    </span>
                  </label>
                  {chosen.includes(contact.id) && (
                    <label className="import__language">
                      <span className="note">{words.language}</span>
                      <select
                        aria-label={words.importLanguageOf(contact.name)}
                        value={languages[contact.id] ?? locale}
                        onChange={(event) =>
                          setLanguages((before) => ({ ...before, [contact.id]: event.target.value }))
                        }
                      >
                        {Object.entries(LANGUAGES).map(([code, name]) => (
                          <option key={code} value={code}>
                            {name}
                          </option>
                        ))}
                      </select>
                    </label>
                  )}
                </li>
              ))}
            </ul>
            <button
              type="button"
              className="button button--main"
              disabled={isBusy || chosen.length === 0}
              onClick={() => void add()}
            >
              {words.importAdd(chosen.length)}
            </button>
            <Link to="/">{words.importBack}</Link>
          </div>
        )}
      </main>
    </>
  );
}
