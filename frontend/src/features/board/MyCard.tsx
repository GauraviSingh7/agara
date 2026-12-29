import { useState } from "react";
import { useWords } from "../../voice/words";
import { Switch } from "../../ui/Switch";
import { Picture } from "../home/Picture";
import { addedOn } from "./dates";
import { Dedication } from "./Dedication";
import { Heart } from "./Icons";
import { changeItem, type MyItem, removeItem } from "./api";
import { byName, findCovers } from "./covers";
import { whereToLook } from "./links";
import { ReviewForm } from "./ReviewForm";
import { useSaving } from "./useSaving";
import { WatchTogether } from "./WatchTogether";
import { useBoardWords } from "./words";

interface MyCardProps {
  item: MyItem;
  /** It was added as done a moment ago, so stars and a few words come next. */
  startsWithReview: boolean;
  onChanged: () => Promise<void>;
  /** It has moved to the other list, to be shown there. */
  onDone: () => void;
  onFindTime: (name: string) => void;
  /** Writes something in the chat, to be sent when they say yes. */
  onTell: (draft: string) => void;
}

/** One of your own items: who sees it, who wants to come along, and what you thought of it. */
export function MyCard({ item, startsWithReview, onChanged, onDone, onFindTime, onTell }: MyCardProps) {
  const words = useBoardWords();
  const { locale } = useWords();
  const [open, setOpen] = useState<"review" | "remove" | "heart" | null>(startsWithReview ? "review" : null);
  const { isBusy, problem, save } = useSaving(onChanged);
  const [isMissing, setIsMissing] = useState(false);
  const isDone = item.state === "done";
  const added = addedOn(item.created_at, locale);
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
      <button
        type="button"
        className="board-item__heart"
        data-on={item.dedicated_to ? true : undefined}
        aria-expanded={open === "heart"}
        aria-label={item.dedicated_to ? words.heartChange(item.dedicated_to) : words.heartAdd}
        onClick={() => setOpen(open === "heart" ? null : "heart")}
      >
        <Heart isFilled={Boolean(item.dedicated_to)} />
        <span className="board-item__heart-caption">{item.dedicated_to ? words.heartCaptionOn : words.heartCaption}</span>
      </button>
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
          {added && <p className="note board-item__added">{words.added(added)}</p>}
          {item.dedicated_to && (
            <p className="board-item__dedication">
              {words.forName(item.dedicated_to)}
              {/* Tells them, through the chat: it is written there for them to look over, and sent on their yes. */}
              <button
                type="button"
                className="board-item__tell"
                onClick={() => onTell(words.tellDraft(item.dedicated_to ?? "", item.title))}
              >
                {words.tell(item.dedicated_to)}
              </button>
            </p>
          )}
          {isDone && item.rating && (
            <p className="board-item__stars" role="img" aria-label={words.star(item.rating)}>
              {"★".repeat(item.rating)}
              <span>{"★".repeat(5 - item.rating)}</span>
            </p>
          )}
          <a className="board-item__link" href={href} target="_blank" rel="noopener noreferrer">
            {words.look(site)}
          </a>
          {/* The same switch as on the form, in the space beside the cover. One control says who sees it,
              so no button changes its words. */}
          <Switch
            isOn={item.is_private}
            name={words.keepPrivate}
            isDisabled={isBusy}
            onChange={(isOn) => void finish({ is_private: isOn })}
          >
            {item.is_private ? words.whoSees.onlyYouNow : words.whoSees.linkedNow}
          </Switch>
        </div>
      </div>
      {isDone && item.review && <p className="board-item__review">{item.review}</p>}
      {!isDone &&
        item.me_too.map(({ person_id, nickname, watch }) => (
          <div key={person_id} className="board-item__together">
            {!watch && <p>{words.wants(nickname)}</p>}
            {item.kind === "film" ? (
              <WatchTogether
                itemId={item.id}
                personId={person_id}
                nickname={nickname}
                watch={watch}
                onChanged={onChanged}
              />
            ) : (
              <button type="button" className="button button--main" onClick={() => onFindTime(nickname)}>
                {words.findTime(nickname)}
              </button>
            )}
          </div>
        ))}

      {open === "heart" && (
        <Dedication
          item={item}
          isBusy={isBusy}
          onSave={(name) => void finish({ dedicated_to: name })}
          onCancel={() => setOpen(null)}
        />
      )}

      {open === "review" ? (
        <ReviewForm
          item={item}
          note={item.is_private ? words.onlyYou : words.linkedWillSee}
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
          <button
            type="button"
            className="board-item__action board-item__action--remove"
            aria-expanded={open === "remove"}
            onClick={() => setOpen(open === "remove" ? null : "remove")}
          >
            {words.remove}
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
