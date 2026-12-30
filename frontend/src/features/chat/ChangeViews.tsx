import { whenOf } from "../../voice/when";
import { useWords } from "../../voice/words";
import type { Run } from "./AgentCard";
import {
  type CancelCard,
  type DroppedCard,
  type MoveCard,
  sayYes,
  settleDropped,
} from "./api";
import { Times } from "./MomentView";
import { Place } from "./Place";

interface ChangeProps<Card> {
  messageId: string;
  card: Card;
  isBusy: boolean;
  run: Run;
}

/** Other times for a call. Nothing changes for the other person before the yes. */
export function MoveView({ messageId, card, isBusy, run }: ChangeProps<MoveCard>) {
  const words = useWords();
  const { nickname, start, options } = card;
  const isSameTime = start !== null && options.includes(start);
  const isMeeting = card.way === "in_person";
  const said = isMeeting ? words.chat.meet : words.chat;
  if (options.length === 0) {
    return (
      <>
        <h2 className="card__title">{words.chat.noMove(nickname)}</h2>
        <p>{start ? said.stillOn(whenOf(start, words.locale)) : words.chat.tryAnother}</p>
      </>
    );
  }
  return (
    <>
      {card.from_answer && <p className="note">{said.fromAnswer(nickname)}</p>}
      <h2 className="card__title">
        {card.minutes
          ? said.lengthTitle(nickname, card.minutes)
          : start
            ? said.moveTitle(nickname)
            : words.chat.offerOthers(nickname)}
      </h2>
      {start && !isSameTime && <p>{words.chat.agreedNow(whenOf(start, words.locale))}</p>}
      {isMeeting && <Place place={card.place} nickname={nickname} />}
      <div>
        <p>{isSameTime ? words.chat.sameTime(nickname) : words.chat.suitBoth}</p>
        <Times options={options} />
      </div>
      <button
        type="button"
        className="button button--main"
        disabled={isBusy}
        onClick={() => run(() => sayYes(messageId, null))}
      >
        {start ? words.chat.yesMove : words.chat.yesOffer}
      </button>
      <p className="note">{words.chat.nothingYet}</p>
    </>
  );
}

export function CancelView({ messageId, card, isBusy, run }: ChangeProps<CancelCard>) {
  const words = useWords();
  const { nickname, start } = card;
  const isMeeting = card.way === "in_person";
  const said = isMeeting ? words.chat.meet : words.chat;
  return (
    <>
      <h2 className="card__title">
        {start ? said.cancelTitle(nickname) : words.chat.stopTitle(nickname)}
      </h2>
      {start && <p className="agreed__time">{whenOf(start, words.locale)}</p>}
      {isMeeting && <Place place={card.place} nickname={nickname} />}
      {!card.has_app && <p>{words.chat.tellThem(nickname)}</p>}
      <button
        type="button"
        className="button button--main"
        disabled={isBusy}
        onClick={() => run(() => sayYes(messageId, null))}
      >
        {start ? words.chat.yesCancel : words.chat.yesStop}
      </button>
      <p className="note">{words.chat.nothingYet}</p>
    </>
  );
}

/** They deleted the call or meeting in Google Calendar. It may have been a slip, so nothing is done yet. */
export function DroppedView({ messageId, card, isBusy, run }: ChangeProps<DroppedCard>) {
  const words = useWords();
  const { nickname, start } = card;
  const choose = (choice: "move" | "cancel" | "keep") => run(() => settleDropped(messageId, choice));
  const isMeeting = card.way === "in_person";
  const said = isMeeting ? words.chat.meet : words.chat;
  return (
    <>
      <h2 className="card__title">{said.droppedTitle(nickname)}</h2>
      <p className="agreed__time">{whenOf(start, words.locale)}</p>
      {isMeeting && <Place place={card.place} nickname={nickname} />}
      <p>{card.has_app ? said.droppedBody(nickname) : words.chat.tellThem(nickname)}</p>
      <button
        type="button"
        className="button button--main"
        disabled={isBusy}
        onClick={() => choose("move")}
      >
        {words.chat.droppedMove}
      </button>
      <button
        type="button"
        className="button button--quiet"
        disabled={isBusy}
        onClick={() => choose("cancel")}
      >
        {said.droppedCancel}
      </button>
      <button
        type="button"
        className="button button--plain"
        disabled={isBusy}
        onClick={() => choose("keep")}
      >
        {said.droppedKeep}
      </button>
    </>
  );
}
