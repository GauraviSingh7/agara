import { Link } from "react-router-dom";
import { whenOf } from "../../voice/when";
import { useWords } from "../../voice/words";
import { type Watch, watchTogether } from "./api";
import { useSaving } from "./useSaving";
import { useBoardWords } from "./words";

interface WatchTogetherProps {
  itemId: string;
  personId: string;
  nickname: string;
  /** Null until it is booked. */
  watch: Watch | null;
  onChanged: () => Promise<void>;
}

/** One tap books a time that suits both, and then this shows when, with the Meet link. */
export function WatchTogether({ itemId, personId, nickname, watch, onChanged }: WatchTogetherProps) {
  const words = useBoardWords();
  const { locale } = useWords();
  const { isBusy, problem, save } = useSaving(onChanged);

  if (watch) {
    return (
      <div className="watch" role="status">
        <p>{words.watching(nickname)}</p>
        <p className="watch__time">{whenOf(watch.start, locale)}</p>
        {watch.join_url ? (
          <a className="button button--main" href={watch.join_url} target="_blank" rel="noopener noreferrer">
            {words.joinMeet}
          </a>
        ) : (
          <>
            <p className="note">{words.noMeetLink}</p>
            <Link className="button button--quiet" to="/">
              {words.openChat}
            </Link>
          </>
        )}
      </div>
    );
  }
  return (
    <div className="watch">
      <button
        type="button"
        className="button button--main"
        disabled={isBusy}
        onClick={() => void save(() => watchTogether(itemId, personId))}
      >
        {isBusy ? words.finding : words.watch(nickname)}
      </button>
      {problem && (
        <p className="note note--problem" role="alert">
          {problem}
        </p>
      )}
    </div>
  );
}
