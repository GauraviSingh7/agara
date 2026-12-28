import { useState } from "react";
import { Picture } from "../home/Picture";
import { changeItem, type LinkedPerson, type MyItem, removeItem } from "./api";
import { byName, findCovers } from "./covers";
import { whereToLook } from "./links";
import { ReviewForm } from "./ReviewForm";
import { useSaving } from "./useSaving";
import { useBoardWords, useNames } from "./words";

interface MyCardProps {
  item: MyItem;
  /** The people you are linked with. They see it, unless you keep it to yourself. */
  linked: LinkedPerson[];
  /** It was added as done a moment ago, so stars and a few words come next. */
  startsWithReview: boolean;
  onChanged: () => Promise<void>;
  /** It has moved to the other list, to be shown there. */
  onDone: () => void;
  onFindTime: (name: string) => void;
}

/** One of your own items: who sees it, who wants to come along, and what you thought of it. */
export function MyCard({ item, linked, startsWithReview, onChanged, onDone, onFindTime }: MyCardProps) {
  const words = useBoardWords();
  const [open, setOpen] = useState<"review" | "remove" | null>(startsWithReview ? "review" : null);
  const { isBusy, problem, save } = useSaving(onChanged);
  const [isMissing, setIsMissing] = useState(false);
  const everyone = useNames(linked);
  const names = item.is_private ? "" : everyone;
  const isDone = item.state === "done";
  const { href, site } = whereToLook(item);

  const finish = async (change: Partial<MyItem>) => {
    if (!(await save(() => changeItem({ ...item, ...change })))) return;
    setOpen(null);
    if (!isDone && change.state === "done") onDone();
  };

  /** For something that went up while the search was down. */
  const findPicture = async () => {
    setIsMissing(false);
    await save(async () => {
      const about = byName(await findCovers(item.kind, item.title), item.title);
      if (about?.picture) await changeItem({ ...item, ...about });
      else setIsMissing(true);
    });
  };

  return (
    <li className="board-item">
      <div className="board-item__head">
        {item.picture && (
          <span className="board__poster">
            <Picture key={item.picture} className="board__picture" src={item.picture} />
          </span>
        )}
        <div className="board-item__about">
          <p className="board-item__kind">{words.kind[item.kind]}</p>
          <h3 className="board-item__title">{item.title}</h3>
          <p className="note">{[item.byline, item.year].filter(Boolean).join(", ")}</p>
          {isDone && item.rating && (
            <p className="board-item__stars" role="img" aria-label={words.star(item.rating)}>
              {"★".repeat(item.rating)}
              <span>{"★".repeat(5 - item.rating)}</span>
            </p>
          )}
          <a className="board-item__link" href={href} target="_blank" rel="noopener noreferrer">
            {words.look(site)}
          </a>
        </div>
      </div>
      {isDone && item.review && <p className="board-item__review">{item.review}</p>}
      <p className="note">
        {item.is_private ? words.onlyYou : names ? words.seenBy(names) : words.linkedSee}
      </p>

      {!isDone &&
        item.me_too.map(({ person_id, nickname }) => (
          <div key={person_id} className="board-item__together">
            <p>{words.wants(nickname)}</p>
            <button type="button" className="button button--main" onClick={() => onFindTime(nickname)}>
              {words.findTime(nickname)}
            </button>
          </div>
        ))}

      {open === "review" ? (
        <ReviewForm
          item={item}
          note={item.is_private ? words.onlyYou : names ? words.willSee(names) : words.linkedWillSee}
          isBusy={isBusy}
          onSave={(rating, review) => void finish({ state: "done", rating, review })}
          onCancel={() => setOpen(null)}
        />
      ) : (
        <div className="board-item__actions">
          <button
            type="button"
            className="button button--quiet board-item__done"
            onClick={() => setOpen("review")}
          >
            {!isDone ? words.markDone[item.kind] : item.rating || item.review ? words.editReview : words.addReview}
          </button>
          {!item.picture && item.kind !== "outing" && (
            <button type="button" className="board-item__action" disabled={isBusy} onClick={() => void findPicture()}>
              {words.findPicture}
            </button>
          )}
          {isDone && (
            <button
              type="button"
              className="board-item__action"
              disabled={isBusy}
              onClick={() => void finish({ state: "want" })}
            >
              {words.again}
            </button>
          )}
          <button
            type="button"
            className="board-item__action"
            disabled={isBusy}
            onClick={() => void finish({ is_private: !item.is_private })}
          >
            {item.is_private ? words.makeOpen : words.makePrivate}
          </button>
          <button
            type="button"
            className="board-item__action"
            aria-expanded={open === "remove"}
            onClick={() => setOpen(open === "remove" ? null : "remove")}
          >
            {words.remove}
          </button>
        </div>
      )}

      {open === "remove" && (
        <>
          <p className="note">{words.removeSure(item.title)}</p>
          <div className="board-item__actions">
            <button
              type="button"
              className="button button--main button--inline"
              disabled={isBusy}
              onClick={() => void save(() => removeItem(item.id))}
            >
              {words.removeYes}
            </button>
            <button type="button" className="button button--plain button--inline" onClick={() => setOpen(null)}>
              {words.removeNo}
            </button>
          </div>
        </>
      )}

      {isMissing && (
        <p className="note" role="status">
          {words.noPicture}
        </p>
      )}
      {problem && (
        <p className="note note--problem" role="alert">
          {problem}
        </p>
      )}
    </li>
  );
}
