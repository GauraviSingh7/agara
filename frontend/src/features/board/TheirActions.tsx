import { addItem, type Board, sayMeToo, type TheirItem } from "./api";
import { whereToLook } from "./links";
import { useSaving } from "./useSaving";
import { WatchTogether } from "./WatchTogether";
import { useBoardWords } from "./words";

interface TheirActionsProps {
  item: TheirItem;
  /** Yours, to know what you have on it already. */
  board: Board;
  onChanged: () => Promise<void>;
  /** Writes it in the chat, where it is sent only when you say so. */
  onAsk: (draft: string) => void;
}

/** What you can do about something a friend has watched, or would like to. */
export function TheirActions({ item, board, onChanged, onAsk }: TheirActionsProps) {
  const words = useBoardWords();
  const { isBusy, problem, save } = useSaving(onChanged);
  const { kind, title, byline, year, picture, link, nickname } = item;
  const { href, site } = whereToLook(item);
  const isOnMine = board.items.some((one) => one.kind === kind && one.title === title);
  const copy = () =>
    addItem({
      kind, title, byline, year, picture, link, is_private: false, state: "want", rating: null, review: null, dedicated_to: null,
    });

  return (
    <>
      <div className="flow__cta">
        {/* The main thing to do with it is to call them about it. Me too is the quiet one beside it. */}
        <button
          type="button"
          className="button button--main button--inline"
          onClick={() => onAsk(words.talk(nickname, title))}
        >
          {words.callAbout(nickname)}
        </button>
        {item.state === "want" && (
          <>
            <button
              type="button"
              className="button button--quiet button--inline"
              aria-pressed={item.me_too}
              disabled={isBusy}
              onClick={() => void save(() => sayMeToo(item.id, !item.me_too))}
            >
              {item.me_too ? `✓ ${words.meToo}` : words.meToo}
            </button>
            {item.me_too && kind !== "film" && (
              <button
                type="button"
                className="button button--quiet button--inline"
                onClick={() => onAsk(words.ask(kind, nickname, title))}
              >
                {words.findTime(nickname)}
              </button>
            )}
          </>
        )}
      </div>
      {kind === "film" && item.state === "want" && item.me_too && (
        <WatchTogether
          itemId={item.id}
          personId={item.person_id}
          nickname={nickname}
          watch={item.watch}
          onChanged={onChanged}
        />
      )}
      <div className="flow__more">
        {isOnMine ? (
          <span style={{ textDecoration: "none", cursor: "auto" }}>{words.onMine}</span>
        ) : (
          <button type="button" disabled={isBusy} onClick={() => void save(copy)}>
            {words.addToMine}
          </button>
        )}
        <a href={href} target="_blank" rel="noopener noreferrer">
          {words.look(site)}
        </a>
      </div>
      {problem && <p role="alert">{problem}</p>}
    </>
  );
}
