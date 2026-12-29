import { BrandBar } from "../../ui/BrandBar";
import { type ReactNode, useCallback, useEffect, useState } from "react";
import { HttpError } from "../../voice/http";
import { Letter } from "../../voice/Letter";
import { ThoughtContent } from "../../voice/ThoughtContent";
import { useLiveThought } from "../../voice/thought";
import { useWords, WordsProvider } from "../../voice/words";
import { useGuestPageWords } from "../../voice/words/guest";
import { type GuestThought, openThought } from "./api";
import { DeleteAnswer } from "./DeleteAnswer";
import { PickTime } from "./PickTime";
import { ReplyForm } from "./ReplyForm";
import "./scripts.css";

type Opening =
  | { state: "loading" }
  | { state: "offline" }
  /** `wasOpen`: it was a real link, so there may be an answer to take back. */
  | { state: "closed"; wasOpen: boolean }
  | { state: "open"; thought: GuestThought };

interface GuestPageProps {
  token: string;
  /** The page's language before the thought has loaded, set by the backend. */
  firstLanguage: string;
}

/** Opens one thought from a WhatsApp link. No account, no app, nothing to learn. */
export function GuestPage({ token, firstLanguage }: GuestPageProps) {
  const [opening, setOpening] = useState<Opening>({ state: "loading" });
  const load = useCallback(() => openThought(token), [token]);

  const open = useCallback(async () => {
    setOpening({ state: "loading" });
    try {
      setOpening({ state: "open", thought: await load() });
    } catch (error) {
      const isClosed = error instanceof HttpError && !error.isTemporary;
      setOpening(
        isClosed ? { state: "closed", wasOpen: error.status === 410 } : { state: "offline" },
      );
    }
  }, [load]);

  useEffect(() => {
    void open();
  }, [open]);

  const language = opening.state === "open" ? opening.thought.listener_language : firstLanguage;
  const words = useGuestPageWords(language);
  useEffect(() => {
    // The language of the interface, so a screen reader uses the right voice.
    document.documentElement.lang = words.locale;
  }, [words]);

  return (
    <WordsProvider value={words}>
      <BrandBar />
      {opening.state === "open" ? (
        <OpenLetter token={token} initial={opening.thought} load={load} />
      ) : (
        <Waiting state={opening.state} onTryAgain={() => void open()}>
          {opening.state === "closed" && opening.wasOpen && <TakeBack token={token} />}
        </Waiting>
      )}
    </WordsProvider>
  );
}

interface OpenLetterProps {
  token: string;
  initial: GuestThought;
  load: () => Promise<GuestThought>;
}

function OpenLetter({ token, initial, load }: OpenLetterProps) {
  const { thought, renew } = useLiveThought(initial, load);
  const words = useWords().guest;
  return (
    <main className="screen">
      <Letter
        from={thought.from_name}
        fromPhotoUrl={thought.from_photo_url}
        to={thought.nickname}
        date={new Date(thought.sent_at)}
      >
        <ThoughtContent thought={thought} from={thought.from_name} renew={renew} />
      </Letter>
      {thought.moment && (
        <PickTime token={token} from={thought.from_name} initial={thought.moment} />
      )}
      {thought.from_phone && <CallBack name={thought.from_name} phone={thought.from_phone} />}
      <ReplyForm
        token={token}
        to={thought.from_name}
        hasReplied={initial.replied}
        isAfterQuestion={Boolean(thought.moment)}
      />
      <p className="promise">
        <span aria-hidden="true">* </span>
        {words.neverAsks}
      </p>
    </main>
  );
}

/** Opens her phone's own dialler, so the last step is the call button she already knows. */
function CallBack({ name, phone }: { name: string; phone: string }) {
  const words = useWords().guest;
  return (
    <section className="stack">
      <a className="button button--main" href={`tel:${phone}`}>
        {words.call(name)}
      </a>
      <p className="note">{words.callNote}</p>
    </section>
  );
}

/** Taking your own words back has no end date, so this is still here when the letter is closed. */
function TakeBack({ token }: { token: string }) {
  const words = useWords().guest;
  const [isDone, setIsDone] = useState(false);
  if (isDone) {
    return (
      <p className="title" role="status">
        {words.deletedTitle}
      </p>
    );
  }
  return (
    <div className="stack">
      <p className="note">{words.closedDelete}</p>
      <DeleteAnswer token={token} onDeleted={() => setIsDone(true)} />
    </div>
  );
}

interface WaitingProps {
  state: "loading" | "offline" | "closed";
  onTryAgain: () => void;
  children?: ReactNode;
}

function Waiting({ state, onTryAgain, children }: WaitingProps) {
  const words = useWords().guest;
  if (state === "loading") {
    return (
      <main className="screen screen--center">
        <p className="title" role="status">
          {words.loading}
        </p>
      </main>
    );
  }
  return (
    <main className="screen screen--center">
      <div className="stack" role="alert">
        <h1 className="title">{state === "closed" ? words.closedTitle : words.offlineTitle}</h1>
        <p className="note">{state === "closed" ? words.closedBody : words.offlineBody}</p>
      </div>
      {state === "offline" && (
        <button type="button" className="button button--main" onClick={onTryAgain}>
          {words.tryAgain}
        </button>
      )}
      {children}
    </main>
  );
}
