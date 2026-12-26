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

/** "Did you two talk?" Yes tells the agent; no answer opens a note for them. */
export function TalkedView({ messageId, card, isBusy, run }: TalkedViewProps) {
  const words = useWords().chat;
  const navigate = useNavigate();
  const leaveNote = () => {
    const state: LeaveNoteState = {
      person: { id: card.person_id, nickname: card.nickname, language: card.language },
    };
    navigate("/record", { state });
  };

  if (card.answer === "yes") return <p>{words.talkedNoted}</p>;
  if (card.answer === "no") {
    return (
      <button type="button" className="button button--main" onClick={leaveNote}>
        {words.leaveNote(card.nickname)}
      </button>
    );
  }
  return (
    <>
      <h2 className="card__title">{words.talkedTitle(card.nickname)}</h2>
      <button
        type="button"
        className="button button--main"
        disabled={isBusy}
        onClick={() => run(() => answerTalked(messageId, true))}
      >
        {words.talkedYes}
      </button>
      <button
        type="button"
        className="button button--quiet"
        disabled={isBusy}
        onClick={() =>
          run(async () => {
            await answerTalked(messageId, false);
            leaveNote();
          })
        }
      >
        {words.talkedNo}
      </button>
    </>
  );
}
