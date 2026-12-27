import { useState } from "react";
import { HttpError } from "../../voice/http";
import { sendOrKeep } from "../../voice/outbox";
import { Recorder } from "../../voice/Recorder";
import { useOutbox } from "../../voice/useOutbox";
import { useWords } from "../../voice/words";
import { replyPath } from "./api";
import { DeleteAnswer } from "./DeleteAnswer";

type Way = "voice" | "text";
type Step = "choose" | "ask" | Way | "sent" | "kept" | "deleted";

interface ReplyFormProps {
  token: string;
  to: string;
  hasReplied: boolean;
  /** There is a question with times above, so answering in words comes second, and is quieter. */
  isAfterQuestion?: boolean;
}

export function ReplyForm({ token, to, hasReplied, isAfterQuestion = false }: ReplyFormProps) {
  const { locale, guest: words } = useWords();
  const [step, setStep] = useState<Step>(hasReplied ? "sent" : "choose");
  const [way, setWay] = useState<Way>("voice");
  // Never remembered between visits: the next person to open this link may be someone else.
  const [hasAgreed, setHasAgreed] = useState(false);
  const [isSending, setIsSending] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  const [line, setLine] = useState("");
  const path = replyPath(token);

  // An answer from an earlier visit, or from before the signal dropped, has now arrived.
  const isAnswering = (now: Step) => now === "ask" || now === "voice" || now === "text";
  useOutbox(path, () => setStep((now) => (isAnswering(now) ? now : "sent")));

  async function send(fields: Record<string, string>, file?: Blob) {
    setIsSending(true);
    setProblem(null);
    try {
      const answer = await sendOrKeep({ path, fields: { ...fields, agrees: "true" }, file });
      setLine("");
      setStep(answer === "kept" ? "kept" : "sent");
    } catch (error) {
      // The backend's sentences are in English, which Hindi readers are shown too, as before.
      const isShown = error instanceof HttpError && (locale === "en-IN" || locale === "hi-IN");
      setProblem((isShown && error.message) || words.failed);
    } finally {
      setIsSending(false);
    }
  }

  function goTo(next: Step) {
    setProblem(null);
    setStep(next);
  }

  /** The microphone and the text box only open after a yes. */
  function answerBy(chosen: Way) {
    setWay(chosen);
    goTo(hasAgreed ? chosen : "ask");
  }

  if (step === "deleted") {
    return (
      <section className="stack">
        <div className="stack" role="status">
          <h2 className="title">{words.deletedTitle}</h2>
          <p className="note">{words.deletedBody}</p>
        </div>
        <button type="button" className="button button--quiet" onClick={() => goTo("choose")}>
          {words.replyAgain}
        </button>
      </section>
    );
  }

  if (step === "sent" || step === "kept") {
    const isSent = step === "sent";
    return (
      <section className="stack">
        <div className="stack" role="status">
          <h2 className="title">{isSent ? words.sentTitle(to) : words.keptTitle}</h2>
          <p className="note">{isSent ? words.sentBody : words.keptBody}</p>
        </div>
        {isSent && (
          <button type="button" className="button button--quiet" onClick={() => goTo("choose")}>
            {words.replyAgain}
          </button>
        )}
        <DeleteAnswer token={token} onDeleted={() => goTo("deleted")} />
      </section>
    );
  }

  if (step === "ask") {
    return (
      <section className="stack">
        <h2 className="title">{words.askTitle}</h2>
        <p>{words.askWho(to)}</p>
        <p>{words.askSarvam(to)}</p>
        <p>{words.askDelete}</p>
        <button
          type="button"
          className="button button--main"
          onClick={() => {
            setHasAgreed(true);
            goTo(way);
          }}
        >
          {words.agree}
        </button>
        <button type="button" className="button button--quiet" onClick={() => goTo("choose")}>
          {words.disagree}
        </button>
      </section>
    );
  }

  return (
    <section className={`stack${isAfterQuestion ? " reply--after" : ""}`}>
      <h2 className="title">{words.replyTitle(to)}</h2>

      {step === "choose" && (
        <div className={isAfterQuestion ? "reply__ways" : "stack"}>
          <button
            type="button"
            className={`button ${isAfterQuestion ? "button--quiet" : "button--main"}`}
            onClick={() => answerBy("voice")}
          >
            {words.replyByVoice}
          </button>
          <button type="button" className="button button--quiet" onClick={() => answerBy("text")}>
            {words.writeBack}
          </button>
        </div>
      )}

      {step === "voice" && (
        <Recorder
          sendLabel={isSending ? words.sending : words.send}
          isSending={isSending}
          onSend={({ blob, durationMs }) =>
            void send({ kind: "voice", duration_ms: String(durationMs) }, blob)
          }
        />
      )}

      {step === "text" && (
        <form
          className="stack"
          onSubmit={(event) => {
            event.preventDefault();
            void send({ kind: "text", words: line });
          }}
        >
          <label className="stack">
            <span>{words.writeLabel}</span>
            <textarea
              className="writing"
              value={line}
              maxLength={800}
              autoFocus
              onChange={(event) => setLine(event.target.value)}
            />
          </label>
          <button className="button button--main" disabled={isSending || !line.trim()}>
            {isSending ? words.sending : words.send}
          </button>
        </form>
      )}

      {problem && (
        <p className="note note--problem" role="alert">
          {problem}
        </p>
      )}
      {step !== "choose" && (
        <button
          type="button"
          className="button button--plain"
          disabled={isSending}
          onClick={() => goTo("choose")}
        >
          {words.cancel}
        </button>
      )}
    </section>
  );
}
