import { useCallback, useState } from "react";
import { TimeButtons } from "../../voice/TimeButtons";
import { whenOf } from "../../voice/when";
import { useWords } from "../../voice/words";
import { Received, type Run, WhatsAppLink } from "./AgentCard";
import {
  addMeetLink,
  answerMoment,
  declineMoment,
  getMessage,
  letAgentAgree,
  lookLater,
  type MomentCard,
  stopWeekly,
} from "./api";
import { Place } from "./Place";

interface MomentViewProps {
  messageId: string;
  card: MomentCard;
  isBusy: boolean;
  run: Run;
}

/** A request to talk or meet, from the first question to the agreed time. */
export function MomentView(props: MomentViewProps) {
  const words = useWords().chat.weekly;
  const { card, isBusy, run } = props;
  return (
    <>
      <Request {...props} />
      {card.is_weekly && (
        <div className="card__more stack">
          <p className="note">{card.is_mine ? words.mine(card.nickname) : words.theirs(card.nickname)}</p>
          <button
            type="button"
            className="button button--plain"
            disabled={isBusy}
            onClick={() => run(() => stopWeekly(card.moment_id))}
          >
            {words.stop}
          </button>
        </div>
      )}
    </>
  );
}

function Request({ messageId, card, isBusy, run }: MomentViewProps) {
  const { chat: words, locale } = useWords();
  const { nickname } = card;
  const isMeeting = card.way === "in_person";
  // The lines that would otherwise speak of a call, or of talking.
  const said = isMeeting ? words.meet : words;
  const isOff = card.moved_from && <p>{said.isOff(whenOf(card.moved_from, locale))}</p>;
  if (card.state === "cancelled") {
    return (
      <>
        <h2 className="card__title">
          {card.moved_from ? said.cancelled(nickname) : words.stopped(nickname)}
        </h2>
        {isOff}
      </>
    );
  }
  if (card.state === "agreed") return <Agreed card={card} isBusy={isBusy} run={run} />;
  if (card.state === "over") return <h2 className="card__title">{words.over}</h2>;
  if (card.state === "none_suited") {
    return card.is_mine ? (
      <>
        <h2 className="card__title">
          {card.has_app ? said.notThisTime(nickname) : words.noneSuited(nickname)}
        </h2>
        <p>{words.tryAnother}</p>
      </>
    ) : (
      <h2 className="card__title">{said.youDeclined(nickname)}</h2>
    );
  }
  if (card.state === "out_of_times") {
    return <OutOfTimes card={card} isBusy={isBusy} run={run} />;
  }
  if (!card.is_mine) {
    return <Question messageId={messageId} card={card} isBusy={isBusy} run={run} />;
  }
  return (
    <>
      <h2 className="card__title">
        {!card.has_app
          ? words.askedLink(nickname)
          : card.is_again
            ? words.askedAgain(nickname)
            : words.asked(nickname)}
      </h2>
      {isOff}
      {isMeeting && <Place place={card.place} nickname={nickname} />}
      {card.is_again && <Times options={card.options} />}
      <p>{words.askedBody}</p>
      {!card.has_app && card.thought_id && (
        <WhatsAppLink thoughtId={card.thought_id} name={nickname} />
      )}
    </>
  );
}

export function Times({ options }: { options: string[] }) {
  const { locale } = useWords();
  return (
    <ul className="card__times">
      {options.map((start) => (
        <li key={start}>{whenOf(start, locale)}</li>
      ))}
    </ul>
  );
}

/** Nothing is left that suits both. Only the asker can say where else to look. */
function OutOfTimes({ card, isBusy, run }: Omit<MomentViewProps, "messageId">) {
  const { chat: words, locale } = useWords();
  return (
    <>
      <h2 className="card__title">{words.outOfTimes(card.nickname)}</h2>
      {card.moved_from && (
        <p>{(card.way === "in_person" ? words.meet : words).isOff(whenOf(card.moved_from, locale))}</p>
      )}
      {card.way === "in_person" && <Place place={card.place} nickname={card.nickname} />}
      <p>{card.is_mine ? words.outOfTimesBody : words.waitForLater(card.nickname)}</p>
      {card.is_mine && (
        <button
          type="button"
          className="button button--main"
          disabled={isBusy}
          onClick={() => run(() => lookLater(card.moment_id))}
        >
          {words.lookLater}
        </button>
      )}
    </>
  );
}

function Question({ messageId, card, isBusy, run }: MomentViewProps) {
  const { chat: words, locale } = useWords();
  const { thought } = card;
  const load = useCallback(async () => {
    const fresh = (await getMessage(messageId)).card;
    if (fresh?.kind !== "moment" || !fresh.thought) throw new Error("no longer there");
    return fresh.thought;
  }, [messageId]);
  const isMeeting = card.way === "in_person";
  return (
    <>
      <h2 className="card__title">
        {isMeeting
          ? card.is_again
            ? words.meet.otherTimes(card.nickname)
            : words.meet.wantsToMeet(card.nickname)
          : card.watching
            ? words.wantsToWatch(card.nickname, card.watching)
            : card.is_again
              ? words.otherTimes(card.nickname, card.minutes)
              : words.wantsToTalk(card.nickname, card.minutes)}
      </h2>
      {card.moved_from && (
        <p>{(isMeeting ? words.meet : words).isOff(whenOf(card.moved_from, locale))}</p>
      )}
      {isMeeting && <Place place={card.place} nickname={card.nickname} />}
      {thought && !card.is_again && <Received initial={thought} from={card.nickname} load={load} />}
      <TimeButtons
        options={card.options}
        isBusy={isBusy}
        noneLabel={words.findOthers}
        onAnswer={(start) => run(() => answerMoment(card.moment_id, start, card.round))}
      />
      <button
        type="button"
        className="button button--plain"
        disabled={isBusy}
        onClick={() => run(() => declineMoment(card.moment_id))}
      >
        {words.notNow}
      </button>
      {isMeeting ? (
        <p className="note">{words.meet.elsewhere(card.nickname)}</p>
      ) : (
        // Only for calls: nobody's agent may say yes to meeting somewhere.
        <div className="card__more stack">
          <p className="note">{words.letAgentBody(card.nickname)}</p>
          <button
            type="button"
            className="button button--quiet"
            disabled={isBusy}
            onClick={() => run(() => letAgentAgree(card.moment_id, true))}
          >
            {words.letAgent}
          </button>
        </div>
      )}
    </>
  );
}

function Agreed({ card, isBusy, run }: Omit<MomentViewProps, "messageId">) {
  const words = useWords();
  const [url, setUrl] = useState("");
  const isMeeting = card.way === "in_person";
  return (
    <>
      <h2 className="card__title">
        {card.watching
          ? words.chat.watching(card.nickname, card.watching)
          : (isMeeting ? words.chat.meet : words.chat).agreed(card.nickname)}
      </h2>
      {card.chosen_start && (
        <p className="agreed__time">{whenOf(card.chosen_start, words.locale)}</p>
      )}
      {isMeeting && <Place place={card.place} nickname={card.nickname} />}
      {!isMeeting && card.join_url && (
        <a className="button button--main" href={card.join_url} target="_blank" rel="noreferrer">
          {words.times.join}
        </a>
      )}
      {!card.join_url && card.way === "phone" && (
        <p>
          {card.is_mine
            ? words.chat.callThen(card.nickname)
            : words.chat.waitForCall(card.nickname)}
        </p>
      )}
      {!card.join_url && card.way === "meet" && (
        <form
          className="stack"
          onSubmit={(event) => {
            event.preventDefault();
            run(() => addMeetLink(card.moment_id, url));
          }}
        >
          <p>{words.chat.noLink}</p>
          <input
            className="composer__input"
            aria-label={words.chat.meetLink}
            placeholder="https://meet.google.com/"
            inputMode="url"
            value={url}
            onChange={(event) => setUrl(event.target.value)}
          />
          <button className="button button--quiet" disabled={isBusy || !url.trim()}>
            {words.chat.addLink}
          </button>
        </form>
      )}
      {card.agent_may_agree && (
        <div className="card__more stack">
          <p className="note">{words.chat.agentMayAgree(card.nickname)}</p>
          <button
            type="button"
            className="button button--plain"
            disabled={isBusy}
            onClick={() => run(() => letAgentAgree(card.moment_id, false))}
          >
            {words.chat.askMeFirst}
          </button>
        </div>
      )}
    </>
  );
}
