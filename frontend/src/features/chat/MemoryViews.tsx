import { request } from "../../voice/http";
import { dateOf } from "../../voice/when";
import { useWords } from "../../voice/words";
import type { Run } from "./AgentCard";
import type { MemoriesCard, MemoryCard } from "./api";

const forget = (id: string) => request<void>(`/v1/memories/${id}`, { method: "DELETE" });

interface Doing {
  isBusy: boolean;
  run: Run;
}

/** Something the agent keeps from now on. */
export function MemoryView({ card, isBusy, run }: Doing & { card: MemoryCard }) {
  const { chat, locale } = useWords();
  const words = chat.memory;
  const { memory } = card;
  if (!memory) return <p>{words.forgotten}</p>;
  return (
    <>
      <h2 className="card__title">{words.kept}</h2>
      <q>{memory.words}</q>
      {card.is_changed && <p className="note">{words.changed(memory.nickname)}</p>}
      {card.is_used_for_times && <p className="note">{words.forTimes(memory.nickname)}</p>}
      {card.reminds_at && (
        <p className="note">{words.birthday(dateOf(card.reminds_at, locale))}</p>
      )}
      <p className="note">{words.onlyYou}</p>
      <button
        type="button"
        className="button button--quiet"
        disabled={isBusy}
        onClick={() => run(() => forget(memory.memory_id))}
      >
        {words.forget}
      </button>
    </>
  );
}

/** Everything they said about one person, or about everyone. */
export function MemoryList({ card, isBusy, run }: Doing & { card: MemoriesCard }) {
  const words = useWords().chat.memory;
  const { nickname, memories } = card;
  if (memories.length === 0) return <p>{words.none(nickname)}</p>;
  return (
    <>
      <h2 className="card__title">{card.to_forget ? words.which : words.about(nickname)}</h2>
      <ul className="lines">
        {memories.map((one) => (
          <li key={one.memory_id} className="lines__one">
            <span>
              <q>{one.words}</q>
              {!nickname && <span className="note lines__when">{one.nickname}</span>}
            </span>
            <button
              type="button"
              className="button button--quiet"
              aria-label={words.forgetThis(one.words)}
              disabled={isBusy}
              onClick={() => run(() => forget(one.memory_id))}
            >
              {words.forget}
            </button>
          </li>
        ))}
      </ul>
      <p className="note">{words.onlyYou}</p>
    </>
  );
}
