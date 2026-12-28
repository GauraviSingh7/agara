import { type FormEvent, useState } from "react";
import { Field } from "../../ui/Field";
import { Picture } from "../home/Picture";
import { type About, addItem, type Item, type Kind, type LinkedPerson } from "./api";
import { byName, findCovers } from "./covers";
import { guessFrom, pastedLink } from "./links";
import { useCovers } from "./useCovers";
import { useSaving } from "./useSaving";
import { useBoardWords, useNames } from "./words";

const KINDS: Kind[] = ["film", "book", "outing"];

interface AddItemProps {
  /** Who will see it. */
  linked: LinkedPerson[];
  onAdded: (item: Item) => Promise<void>;
}

/** One line for a name or a link. For a link, its name is guessed from the address, to put right. */
export function AddItem({ linked, onAdded }: AddItemProps) {
  const words = useBoardWords();
  const names = useNames(linked);
  const [text, setText] = useState("");
  const [name, setName] = useState("");
  const [kind, setKind] = useState<Kind>("film");
  const [state, setState] = useState<Item["state"]>("want");
  const [isPrivate, setIsPrivate] = useState(false);
  /** The one tapped, or null for none of them. Undefined until something is tapped. */
  const [tapped, setTapped] = useState<About | null>();
  const { isBusy, problem, save } = useSaving();
  const link = pastedLink(text);
  const title = (link ? name : text).trim();
  const found = useCovers(kind, title);
  const covers = found ?? [];
  const isLooking = found === null && kind !== "outing" && title.length > 1;
  // The first by exactly this name is most likely it. Another can be tapped, or none.
  const chosen = tapped === undefined ? byName(covers, title) : tapped;

  const type = (value: string) => {
    setText(value);
    setTapped(undefined);
    const url = pastedLink(value);
    if (!url) return;
    const guess = guessFrom(url);
    setName(guess.title);
    if (guess.kind) setKind(guess.kind);
  };

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    if (!title || isBusy) return;
    const add = async () => {
      // Someone quick may be here before the search is, and still wants the picture.
      const about = isLooking ? byName(await findCovers(kind, title), title) : chosen;
      const added = await addItem({
        ...(about ?? { title, byline: null, year: null, picture: null }),
        kind,
        link: link?.href ?? null,
        is_private: isPrivate,
        state,
        rating: null,
        review: null,
      });
      await onAdded(added);
    };
    if (await save(add)) {
      setText("");
      setName("");
      setTapped(undefined);
    }
  };

  return (
    <form className="board__add stack" onSubmit={(event) => void submit(event)}>
      <Field label={words.what} note={words.whatNote}>
        <input value={text} maxLength={link ? 500 : 120} onChange={(event) => type(event.target.value)} />
      </Field>
      {link && (
        <Field label={words.called}>
          <input
            value={name}
            maxLength={120}
            onChange={(event) => {
              setName(event.target.value);
              setTapped(undefined);
            }}
          />
        </Field>
      )}
      <div className="board__choices" role="group" aria-label={words.kindLabel}>
        {KINDS.map((one) => (
          <button
            key={one}
            type="button"
            className="board__choice"
            aria-pressed={kind === one}
            onClick={() => {
              setKind(one);
              setTapped(undefined);
            }}
          >
            {words.kind[one]}
          </button>
        ))}
      </div>
      <div className="board__choices" role="group" aria-label={words.whichList}>
        {(["want", "done"] as const).map((one) => (
          <button
            key={one}
            type="button"
            className="board__choice"
            aria-pressed={state === one}
            onClick={() => setState(one)}
          >
            {(one === "want" ? words.wantTo : words.markDone)[kind]}
          </button>
        ))}
      </div>
      {isLooking && (
        <p className="note" role="status">
          {words.looking}
        </p>
      )}
      {covers.length > 0 && (
        <>
          <p className="note">{words.which}</p>
          <div className="board__covers" role="group" aria-label={words.which}>
            {covers.map((one, at) => (
              <button
                key={at}
                type="button"
                className="board__cover"
                aria-pressed={one === chosen}
                onClick={() => setTapped(one === chosen ? null : one)}
              >
                <span className="board__poster">
                  {one.picture && <Picture key={one.picture} className="board__picture" src={one.picture} />}
                </span>
                <span>{[one.title, one.year].filter(Boolean).join(", ")}</span>
              </button>
            ))}
          </div>
        </>
      )}
      <label className="check">
        <input type="checkbox" checked={isPrivate} onChange={(event) => setIsPrivate(event.target.checked)} />
        <span>
          {words.keepPrivate}
          <span className="note board__who">
            {isPrivate ? words.onlyYou : names ? words.willSee(names) : words.linkedWillSee}
          </span>
        </span>
      </label>
      <button type="submit" className="button button--main" disabled={!title || isBusy}>
        {isBusy ? words.adding : words.add}
      </button>
      {problem && (
        <p className="note note--problem" role="alert">
          {problem}
        </p>
      )}
    </form>
  );
}
