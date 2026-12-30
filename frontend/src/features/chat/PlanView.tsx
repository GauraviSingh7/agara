import { useLayoutEffect, useRef, useState } from "react";
import { Player } from "../../voice/Player";
import { languageName } from "../../voice/ThoughtContent";
import { whenOf } from "../../voice/when";
import { useWords } from "../../voice/words";
import type { Run } from "./AgentCard";
import { getMessage, type PlanCard, sayYes } from "./api";
import { PlanPlace } from "./PlanPlace";
import { PlaceFinder } from "../suggestions/PlaceFinder";

interface PlanViewProps {
  messageId: string;
  card: PlanCard;
  isBusy: boolean;
  run: Run;
}

// The border, which scrollHeight leaves out.
const EDGES = 4;

/** What will be sent, to whom, and the one tap that sends it. */
export function PlanView({ messageId, card, isBusy, run }: PlanViewProps) {
  const words = useWords();
  const { nickname, minutes, options } = card;
  const [voice] = useState(card.voice_url);
  const [isLine, setIsLine] = useState(!voice);
  const meet = words.chat.meet;
  const isMeeting = card.way === "in_person";
  // Only what they typed is kept, so the usual line follows the card if it turns into a call.
  const [typedLine, setLine] = useState<string | null>(null);
  const usualLine = isMeeting ? meet.line : words.chat.line;
  const line = typedLine ?? card.words_to_send ?? (minutes ? usualLine : "");
  const [place, setPlace] = useState<string | null>(null);
  // A home is not somewhere to check or book, unless they have typed another place.
  const isHome = card.place?.kind === "my_home" || card.place?.kind === "their_home";
  const box = useRef<HTMLTextAreaElement>(null);

  // They should see all of what will be sent. The styles do this by themselves in newer browsers.
  useLayoutEffect(() => {
    if (!box.current || globalThis.CSS?.supports?.("field-sizing", "content")) return;
    box.current.style.height = "auto";
    box.current.style.height = `${box.current.scrollHeight + EDGES}px`;
  }, [line, isLine]);

  const yes = card.has_app
    ? minutes
      ? words.chat.yesAsk(nickname)
      : words.chat.yesSend(nickname)
    : words.chat.yesLink(nickname);

  return (
    <>
      {card.from_answer && (
        <p className="note">{(isMeeting ? meet : words.chat).fromAnswer(nickname)}</p>
      )}
      {card.is_again_this_week && <p className="note">{words.chat.weekly.again(nickname)}</p>}
      <h2 className="card__title">
        {!minutes
          ? words.chat.sendTitle(nickname)
          : isMeeting
            ? meet.askTitle(nickname)
            : words.chat.askTitle(nickname, minutes)}
      </h2>
      {isMeeting && (
        <>
          <PlanPlace card={card} typed={place} onType={setPlace} />
          {(card.can_suggest || card.places) && (
            <PlaceFinder
              messageId={messageId}
              card={card}
              hasTypedPlace={Boolean(place?.trim())}
              isBusy={isBusy}
              run={run}
            />
          )}
          {(!isHome || place !== null) && <p className="note">{meet.cantCheck}</p>}
          {!card.has_app && <p className="note">{meet.linkShowsPlace(nickname)}</p>}
        </>
      )}
      {card.is_language_asked && card.language && (
        <p>{words.chat.inLanguage(nickname, languageName(words.languageNames, card.language))}</p>
      )}
      {options.length > 0 && (
        <div>
          {card.because.map((said) => (
            <p key={said} className="note">
              {words.chat.memory.because} <q>{said}</q>
            </p>
          ))}
          <p>{words.chat.choices(nickname)}</p>
          <ul className="card__times">
            {options.map((start) => (
              <li key={start}>{whenOf(start, words.locale)}</li>
            ))}
          </ul>
        </div>
      )}
      {voice && !isLine ? (
        <div className="stack">
          <p>{words.chat.withNote(nickname)}</p>
          <Player
            src={voice}
            label={words.chat.yourNote}
            durationMs={card.voice_ms}
            look="quiet"
            renew={async () => {
              const fresh = (await getMessage(messageId)).card;
              return fresh?.kind === "plan" ? fresh.voice_url : null;
            }}
          />
          {card.voice_words && <q className="note">{card.voice_words}</q>}
        </div>
      ) : (
        <label className="stack">
          <span>{words.chat.withLine(nickname)}</span>
          <textarea
            ref={box}
            className="writing card__line"
            value={line}
            maxLength={800}
            onChange={(event) => setLine(event.target.value)}
          />
        </label>
      )}
      <button
        type="button"
        className="button button--main"
        disabled={isBusy || (isLine && !line.trim())}
        onClick={() => {
          const changes = isMeeting && place !== null ? { place: place.trim() } : undefined;
          run(() => sayYes(messageId, isLine ? line : null, changes));
        }}
      >
        {yes}
      </button>
      {voice && (
        <button
          type="button"
          className="button button--plain"
          disabled={isBusy}
          onClick={() => setIsLine(!isLine)}
        >
          {isLine ? words.chat.useNote : words.chat.useLine}
        </button>
      )}
      {isMeeting && (
        <button
          type="button"
          className="button button--quiet"
          disabled={isBusy}
          onClick={() => run(() => sayYes(messageId, null, { as_call: true }))}
        >
          {meet.asCall}
        </button>
      )}
      {card.repeats === "weekly" && <p className="note">{words.chat.weekly.plan(nickname)}</p>}
      {card.is_only_once && (
        <p className="note">{isMeeting ? meet.onlyNext : words.chat.onlyNextCall}</p>
      )}
      {card.is_apart && <p className="note">{isMeeting ? meet.oneEach : words.chat.oneEach}</p>}
      {card.left_out && <p className="note">{words.chat.leftOut(card.left_out)}</p>}
      <p className="note">{words.chat.change}</p>
    </>
  );
}
