import { useNavigate } from "react-router-dom";
import { useWords } from "../../voice/words";
import type { Run } from "../chat/AgentCard";
import { answerTalked, type TalkedCard } from "../chat/api";
import type { LeaveNoteState } from "./LeaveNote";

interface TalkedViewProps {
  messageId: string;
  card: TalkedCard;
  isBusy: boolean;
  run: Run;
}

/**
 * "Did you two talk?" Yes tells the agent; no answer opens a note for them.
 * After meeting it asks whether they met, and a no is only noted: there was no ring to miss.
 */
export function TalkedView({ messageId, card, isBusy, run }: TalkedViewProps) {
  const words = useWords().chat;
  const navigate = useNavigate();
  const leaveNote = () => {
    const state: LeaveNoteState = {
      person: { id: card.person_id, nickname: card.nickname, language: card.language },
    };
    navigate("/record", { state });
  };

  const isMeeting = card.way === "in_person";
  const asked = isMeeting ? words.meet : words;

  if (card.answer === "yes") return <p>{words.talkedNoted}</p>;
  if (card.answer === "no") {
    if (isMeeting) return <p>{words.meet.notMet}</p>;
    return (
      <button type="button" className="button button--main" onClick={leaveNote}>
        {words.leaveNote(card.nickname)}
      </button>
    );
  }
  return (
    <>
      <h2 className="card__title">{asked.talkedTitle(card.nickname)}</h2>
      <button
        type="button"
        className="button button--main"
        disabled={isBusy}
        onClick={() => run(() => answerTalked(messageId, true))}
      >
        {asked.talkedYes}
      </button>
      <button
        type="button"
        className="button button--quiet"
        disabled={isBusy}
        onClick={() =>
          run(async () => {
            await answerTalked(messageId, false);
            if (!isMeeting) leaveNote();
          })
        }
      >
        {asked.talkedNo}
      </button>
    </>
  );
}
