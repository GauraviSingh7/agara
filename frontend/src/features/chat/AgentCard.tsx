import { type ReactNode, useCallback, useState } from "react";
import { AddPersonLink } from "../circle/AddPersonLink";
import { HttpError } from "../../voice/http";
import { ThoughtContent } from "../../voice/ThoughtContent";
import { type ThoughtView, useLiveThought } from "../../voice/thought";
import { whenOf } from "../../voice/when";
import { useWords } from "../../voice/words";
import { startCall } from "../calls/api";
import { TalkedView } from "../calls/TalkedView";
import { LinkedNote } from "../linking/LinkedNote";
import { NearbyCardView } from "../nearby/NearbyCard";
import { SuggestionsView } from "../suggestions/SuggestionsView";
import { DeleteThought } from "../thoughts/DeleteThought";
import { ShareLink } from "../thoughts/ShareLink";
import {
  type CallCard,
  choosePerson,
  getMessage,
  type Message,
  type ThoughtCard,
  type WhoCard,
} from "./api";
import { CalendarView } from "./CalendarView";
import { CancelView, DroppedView, MoveView } from "./ChangeViews";
import { MemoryList, MemoryView } from "./MemoryViews";
import { MomentView } from "./MomentView";
import { Place } from "./Place";
import { timeOf } from "./time";
import { PlanView } from "./PlanView";
import { ReminderList, ReminderView } from "./ReminderViews";

interface AgentCardProps {
  message: Message;
  /** A later card shows how this request ended, so this one is kept short. */
  isSettledLater: boolean;
  onChanged: () => Promise<void>;
  /** Puts a line in the message box, for them to send. */
  onDraft: (line: string) => void;
}

/** What the agent answers with. Every kind of card has its own buttons, and no typing is needed. */
export function AgentCard({ message, isSettledLater, onChanged, onDraft }: AgentCardProps) {
  const { chat: words, locale } = useWords();
  const { run, isBusy, problem } = useAction(onChanged);
  const { card } = message;
  if (!card) return <p className="note">{words.gone}</p>;

  function content(shown: NonNullable<Message["card"]>): ReactNode {
    switch (shown.kind) {
      case "who":
        return (
          <WhoView
            card={shown}
            isBusy={isBusy}
            onChoose={(personId) => run(() => choosePerson(message.id, personId))}
          />
        );
      case "plan":
        return <PlanView messageId={message.id} card={shown} isBusy={isBusy} run={run} />;
      case "moment":
        return isSettledLater ? (
          <p>{(shown.way === "in_person" ? words.meet : words).earlier(shown.nickname)}</p>
        ) : (
          <MomentView messageId={message.id} card={shown} isBusy={isBusy} run={run} />
        );
      case "move":
        return <MoveView messageId={message.id} card={shown} isBusy={isBusy} run={run} />;
      case "cancel":
        return <CancelView messageId={message.id} card={shown} isBusy={isBusy} run={run} />;
      case "dropped":
        return <DroppedView messageId={message.id} card={shown} isBusy={isBusy} run={run} />;
      case "thought":
        return <ThoughtCardView messageId={message.id} card={shown} onChanged={onChanged} />;
      case "call":
        return <CallView card={shown} />;
      case "talked":
        return <TalkedView messageId={message.id} card={shown} isBusy={isBusy} run={run} />;
      case "no_times":
        return (
          <p>{(shown.way === "in_person" ? words.meet : words).noTimes(shown.nickname)}</p>
        );
      case "help":
        return (
          <>
            <p>{words.helpFor[shown.why]}</p>
            {shown.why === "nobody_yet" && <AddPersonLink />}
          </>
        );
      case "reminder":
        return <ReminderView card={shown} isBusy={isBusy} run={run} />;
      case "reminders":
        return <ReminderList list={shown.reminders} isBusy={isBusy} run={run} />;
      case "memory":
        return <MemoryView card={shown} isBusy={isBusy} run={run} />;
      case "memories":
        return <MemoryList card={shown} isBusy={isBusy} run={run} />;
      case "calendar":
        return <CalendarView card={shown} />;
      case "suggestions":
        return <SuggestionsView messageId={message.id} card={shown} isBusy={isBusy} run={run} />;
      case "nearby":
        return <NearbyCardView card={shown} onDraft={onDraft} />;
      case "linked":
        return <LinkedNote card={shown} />;
    }
  }

  return (
    <div className="card stack">
      {content(card)}
      {problem && (
        <p className="note note--problem" role="alert">
          {problem}
        </p>
      )}
      <time className="bubble__time" dateTime={message.created_at}>
        {timeOf(message.created_at, locale)}
      </time>
    </div>
  );
}

export type Run = (action: () => Promise<unknown>) => void;

/** Does one thing at a time, then shows how the chat stands now. */
function useAction(onChanged: () => Promise<void>): {
  run: Run;
  isBusy: boolean;
  problem: string | null;
} {
  const words = useWords().chat;
  const [isBusy, setIsBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);

  async function act(action: () => Promise<unknown>) {
    setIsBusy(true);
    setProblem(null);
    try {
      await action();
      await onChanged();
    } catch (error) {
      setProblem((error instanceof HttpError && error.message) || words.failed);
    } finally {
      setIsBusy(false);
    }
  }
  return { run: (action) => void act(action), isBusy, problem };
}

interface WhoViewProps {
  card: WhoCard;
  isBusy: boolean;
  onChoose: (personId: string) => void;
}

function WhoView({ card, isBusy, onChoose }: WhoViewProps) {
  const words = useWords().chat.who;
  const question =
    card.why === "not_in_circle" && card.name_said
      ? words.not_in_circle(card.name_said)
      : words[card.why === "not_in_circle" ? "nobody_named" : card.why];
  return (
    <>
      <h2 className="card__title">{question}</h2>
      <ul className="choices">
        {card.people.map((person) => (
          <li key={person.person_id}>
            <button
              type="button"
              className="choice"
              disabled={isBusy}
              onClick={() => onChoose(person.person_id)}
            >
              {person.nickname}
              <span className="choice__end" aria-hidden="true">
                →
              </span>
            </button>
          </li>
        ))}
      </ul>
      {card.why === "not_in_circle" && <AddPersonLink name={card.name_said} />}
    </>
  );
}

function CallView({ card }: { card: CallCard }) {
  const words = useWords();
  // Someone who can only be rung is rung now, to agree on the meeting by voice.
  const isMeeting = card.way === "in_person";
  return (
    <>
      <h2 className="card__title">
        {isMeeting
          ? words.chat.meet.callToAgree(card.nickname)
          : card.best_time
            ? words.chat.callAt(card.nickname)
            : words.chat.callNow(card.nickname)}
      </h2>
      {isMeeting && <Place place={card.place} nickname={card.nickname} />}
      {card.best_time && (
        <p className="agreed__time">{whenOf(card.best_time, words.locale)}</p>
      )}
      {card.kept_in && (
        <p className="note">
          {card.kept_in === "calendar" ? words.chat.inCalendar : words.chat.inReminders}
        </p>
      )}
      {card.phone ? (
        <a
          className="button button--main"
          href={`tel:${card.phone}`}
          // The dialler opens at once; the chat asks afterwards whether you talked.
          onClick={() => void startCall(card.person_id, card.nudge_id).catch(() => undefined)}
        >
          {words.chat.call(card.nickname)}
        </a>
      ) : (
        <p className="note">{words.chat.noNumber(card.nickname)}</p>
      )}
      {card.left_out && <p className="note">{words.chat.leftOut(card.left_out)}</p>}
    </>
  );
}

interface ThoughtCardViewProps {
  messageId: string;
  card: ThoughtCard;
  onChanged: () => Promise<void>;
}

function ThoughtCardView({ messageId, card, onChanged }: ThoughtCardViewProps) {
  const words = useWords().chat;
  const load = useCallback(async () => {
    const fresh = await getMessage(messageId);
    return fresh.card?.kind === "thought" ? fresh.card.thought : card.thought;
  }, [messageId, card.thought]);
  const remove = card.thought_id && (
    <DeleteThought thoughtId={card.thought_id} onDeleted={() => void onChanged()} />
  );
  if (!card.is_mine) {
    return (
      <>
        <h2 className="card__title">{words.from(card.nickname)}</h2>
        <Received initial={card.thought} from={card.nickname} load={load} />
        {remove}
      </>
    );
  }
  if (card.has_app) {
    return (
      <>
        <h2 className="card__title">{words.sent(card.nickname)}</h2>
        {remove}
      </>
    );
  }
  return (
    <>
      <h2 className="card__title">{words.ready(card.nickname)}</h2>
      {card.thought_id && <WhatsAppLink thoughtId={card.thought_id} name={card.nickname} />}
      {remove}
    </>
  );
}

interface ReceivedProps {
  initial: ThoughtView;
  from: string;
  /** Must keep its identity between renders. */
  load: () => Promise<ThoughtView>;
}

/** Their real voice, then their words in your language. */
export function Received({ initial, from, load }: ReceivedProps) {
  const { thought, renew } = useLiveThought(initial, load);
  return <ThoughtContent thought={thought} from={from} renew={renew} />;
}

/** Each link is a new key, so one is only made when it is asked for. */
export function WhatsAppLink({ thoughtId, name }: { thoughtId: string; name: string }) {
  const words = useWords().chat;
  const [isWanted, setIsWanted] = useState(false);
  if (isWanted) return <ShareLink thoughtId={thoughtId} name={name} />;
  return (
    <button type="button" className="button button--main" onClick={() => setIsWanted(true)}>
      {words.getLink}
    </button>
  );
}
