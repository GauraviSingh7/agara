import { useEffect, useState, type FormEvent } from "react";
import "./auth.css";
import { HttpError } from "../../voice/http";
import type { Gender, Me, Setup } from "./api";
import { AppNav } from "../../ui/AppNav";
import { Field } from "../../ui/Field";
import { CalendarSection } from "../calendar/CalendarSection";
import { TastesSection } from "../suggestions/TastesSection";
import { DEMO_PEOPLE } from "./session";
import { useDemoWords } from "../demo/words";
import { useAuthWords } from "./words";

/** In their own script, so people can find theirs before the app speaks it. */
export const LANGUAGES = {
  "en-IN": "English",
  "hi-IN": "हिन्दी",
  "bn-IN": "বাংলা",
  "gu-IN": "ગુજરાતી",
  "kn-IN": "ಕನ್ನಡ",
  "ml-IN": "മലയാളം",
  "mr-IN": "मराठी",
  "od-IN": "ଓଡ଼ିଆ",
  "pa-IN": "ਪੰਜਾਬੀ",
  "ta-IN": "தமிழ்",
  "te-IN": "తెలుగు",
};

interface Props {
  me: Me;
  onSave: (setup: Setup) => Promise<void>;
  onSignOut: () => Promise<void>;
  /** Sign out and be remembered here. Without it, signing out asks nothing. */
  onStepAway?: () => void;
  /** In the public demo nobody is signed in, so they leave it instead. */
  isDemoVisit?: boolean;
}

/** Sets up your agent the first time, and changes it later. */
export function SetupScreen({ me, onSave, onSignOut, onStepAway, isDemoVisit = false }: Props) {
  const words = useAuthWords();
  const demoWords = useDemoWords();
  const isFirstTime = me.account === null;
  const asksToRemember = onStepAway !== undefined && !isFirstTime;
  const [isLeaving, setIsLeaving] = useState(false);
  const draftKey = `agara-setup-${me.user_id}`;
  const [setup, setSetup] = useState<Setup>(() => (isFirstTime && readDraft(draftKey)) || start(me));
  const [isSaving, setIsSaving] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);

  useEffect(() => {
    // A phone may drop the page while they look something up. Nothing typed is lost.
    if (isFirstTime) sessionStorage.setItem(draftKey, JSON.stringify(setup));
  }, [draftKey, isFirstTime, setup]);

  useEffect(() => {
    if (!isLeaving) return;
    // Like the bell's panel: a tap anywhere else, or Escape, closes it.
    const outside = (event: MouseEvent) => {
      const isInside = (event.target as Element).closest(".setup__leaving, .setup__signout");
      if (!isInside) setIsLeaving(false);
    };
    const escape = (event: KeyboardEvent) => event.key === "Escape" && setIsLeaving(false);
    document.addEventListener("mousedown", outside);
    document.addEventListener("keydown", escape);
    return () => {
      document.removeEventListener("mousedown", outside);
      document.removeEventListener("keydown", escape);
    };
  }, [isLeaving]);

  const change = (changes: Partial<Setup>) => setSetup((before) => ({ ...before, ...changes }));

  const attempt = async (work: () => Promise<void>) => {
    setIsSaving(true);
    setProblem(null);
    try {
      await work();
      sessionStorage.removeItem(draftKey);
    } catch (error) {
      setProblem((error instanceof HttpError && error.message) || words.failed);
      setIsSaving(false);
    }
  };

  const save = (event: FormEvent) => {
    event.preventDefault();
    void attempt(() => onSave({ ...setup, phone: setup.phone?.trim() || null }));
  };

  const title = isFirstTime ? words.setUp : words.settings;
  const signOut = (
    <button
      type="button"
      className="setup__signout"
      disabled={isSaving}
      aria-expanded={asksToRemember ? isLeaving : undefined}
      onClick={() => (asksToRemember ? setIsLeaving(!isLeaving) : void attempt(onSignOut))}
    >
      {isDemoVisit ? demoWords.exit : words.signOut}
    </button>
  );

  return (
    <>
      {!isFirstTime && <AppNav />}
      <main className="setup">
        <header className="setup__aside haze haze--day">
          {/* Signing out is up here, in plain words, where it is seen, and not under Save where it was lost. */}
          {isFirstTime && (
            <div className="setup__bar">
              <span className="wordmark">agara</span>
              {signOut}
            </div>
          )}
          <div className={isFirstTime ? "stack settle" : "setup__titlebar settle"}>
            <h1 className="title">{title}</h1>
            {isFirstTime ? <p className="lede">{words.setUpBody}</p> : signOut}
          </div>
          {asksToRemember && isLeaving && (
            <div className="setup__leaving" role="group" aria-label={words.signOut}>
              <button type="button" disabled={isSaving} onClick={onStepAway}>
                <strong>{words.remember}</strong>
                <span>{words.rememberNote}</span>
              </button>
              <button type="button" disabled={isSaving} onClick={() => void attempt(onSignOut)}>
                <strong>{words.dontRemember}</strong>
                <span>{words.dontRememberNote}</span>
              </button>
            </div>
          )}
        </header>
        <form className={`setup__form${isFirstTime ? "" : " setup__form--before"}`} onSubmit={save}>
          <fieldset className="setup__group">
            <legend className="setup__legend">
              {words.groupYou}
            </legend>
            <Field label={words.name}>
              <input
                required
                maxLength={40}
                autoComplete="name"
                value={setup.name}
                onChange={(event) => change({ name: event.target.value })}
              />
            </Field>
            <Field label={words.agentName} note={words.agentNameNote}>
              <input
                required
                maxLength={24}
                autoComplete="off"
                value={setup.agent_name}
                onChange={(event) => change({ agent_name: event.target.value })}
              />
            </Field>
          </fieldset>

          <fieldset className="setup__group">
            <legend className="setup__legend">
              {words.groupVoice}
            </legend>
            <Field label={words.language}>
              <select
                value={setup.language}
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
                value={setup.gender ?? ""}
                onChange={(event) => change({ gender: (event.target.value || null) as Gender | null })}
              >
                <option value="">{words.notSaid}</option>
                <option value="Female">{words.female}</option>
                <option value="Male">{words.male}</option>
              </select>
            </Field>
          </fieldset>

          <fieldset className="setup__group">
            <legend className="setup__legend">
              {words.groupReach}
            </legend>
            <Field label={words.phone} note={words.phoneNote}>
              <input
                type="tel"
                autoComplete="tel"
                placeholder="+91 98765 43210"
                value={setup.phone ?? ""}
                onChange={(event) => change({ phone: event.target.value })}
              />
            </Field>
            <Field label={words.timeZone}>
              <select
                value={setup.time_zone}
                onChange={(event) => change({ time_zone: event.target.value })}
              >
                {timeZones(setup.time_zone).map((zone) => (
                  <option key={zone} value={zone}>
                    {zone.replaceAll("_", " ")}
                  </option>
                ))}
              </select>
            </Field>
          </fieldset>

          <fieldset className="setup__group">
            <legend className="setup__legend">
              {words.quiet}
            </legend>
            <p className="note">{words.quietNote}</p>
            <div className="setup__times">
              <Field label={words.from}>
                <input
                  type="time"
                  required
                  value={setup.quiet_from}
                  onChange={(event) => change({ quiet_from: event.target.value })}
                />
              </Field>
              <Field label={words.until}>
                <input
                  type="time"
                  required
                  value={setup.quiet_until}
                  onChange={(event) => change({ quiet_until: event.target.value })}
                />
              </Field>
            </div>
          </fieldset>

            <div className="setup__actions">
            {isFirstTime && (
              <label className="check">
                <input
                  type="checkbox"
                  required
                  checked={setup.agrees_to_sarvam}
                  onChange={(event) => change({ agrees_to_sarvam: event.target.checked })}
                />
                <span>{words.agree}</span>
              </label>
            )}
            {problem && (
              <p className="note note--problem" role="alert">
                {problem}
              </p>
            )}
            <button type="submit" className="button button--main" disabled={isSaving}>
              {isFirstTime ? words.finish : words.save}
            </button>
          </div>
        </form>
        {!isFirstTime && (
          <div className="setup__form setup__form--after">
            <CalendarSection />
            <TastesSection />
          </div>
        )}
      </main>
    </>
  );
}

function start(me: Me): Setup {
  if (me.account) {
    return {
      ...me.account,
      quiet_from: me.account.quiet_from.slice(0, 5),
      quiet_until: me.account.quiet_until.slice(0, 5),
      agrees_to_sarvam: true,
    };
  }
  const spoken = navigator.language.split("-")[0];
  return {
    name: me.suggested_name || DEMO_PEOPLE.find((person) => person.id === me.user_id)?.name || "",
    agent_name: "",
    language: Object.keys(LANGUAGES).find((code) => code.split("-")[0] === spoken) ?? "en-IN",
    gender: null,
    phone: null,
    time_zone: Intl.DateTimeFormat().resolvedOptions().timeZone,
    quiet_from: "22:00",
    quiet_until: "08:00",
    agrees_to_sarvam: false,
  };
}

function readDraft(key: string): Setup | null {
  const kept = sessionStorage.getItem(key);
  return kept ? (JSON.parse(kept) as Setup) : null;
}

/** Older browsers have no list, and some list a zone under another name than their own. */
function timeZones(mine: string): string[] {
  return [...new Set([mine, ...(Intl.supportedValuesOf?.("timeZone") ?? [])])].sort();
}
