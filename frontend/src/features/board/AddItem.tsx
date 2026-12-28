import { type FormEvent, useRef, useState } from "react";
import { Field } from "../../ui/Field";
import { Switch } from "../../ui/Switch";
import { Picture } from "../home/Picture";
import { KindIcon } from "./Icons";
import { addItem, type Item, type Kind } from "./api";
import { byName, type Cover, findCovers, readSpotify } from "./covers";
import { guessFrom, pastedLink } from "./links";
import { useCovers } from "./useCovers";
import { useSaving } from "./useSaving";
import { useBoardWords } from "./words";

const KINDS: Kind[] = ["film", "book", "music", "outing"];

interface AddItemProps {
  onAdded: (item: Item) => Promise<void>;
}

/** One line for a name or a link. For a link, its name is guessed from the address, to put right. */
export function AddItem({ onAdded }: AddItemProps) {
  const words = useBoardWords();
  const [text, setText] = useState("");
  const [name, setName] = useState("");
  const [kind, setKind] = useState<Kind>("film");
  const [state, setState] = useState<Item["state"]>("want");
  const [isPrivate, setIsPrivate] = useState(false);
  /** The one tapped, or null for none of them. Undefined until something is tapped. */
  const [tapped, setTapped] = useState<Cover | null>();
  /** Which pasted link is being read, so that a slow answer for an old one is not used. */
  const reading = useRef(0);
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
    // A song or an album on Spotify says what it is called, and has its cover.
    const turn = ++reading.current;
    void readSpotify(url).then((cover) => {
      if (!cover || turn !== reading.current) return;
      setName(cover.title);
      setTapped(cover);
    });
  };

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    if (!title || isBusy) return;
    const add = async () => {
      // Someone quick may be here before the search is, and still wants the picture.
      // One that was read from a pasted link, or tapped, is the one, whatever the search finds.
      const about = tapped ?? (isLooking ? byName(await findCovers(kind, title), title) : chosen);
      const added = await addItem({
        title: about?.title ?? title,
        byline: about?.byline ?? null,
        year: about?.year ?? null,
        picture: about?.picture ?? null,
        kind,
        // What was pasted, or else where a song or an album was found.
        link: link?.href ?? about?.link ?? null,
        is_private: isPrivate,
        state,
        rating: null,
        review: null,
        dedicated_to: null,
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
      {/* What it is: the main choice, so a joined bar with a picture for each. */}
      <div className="board__kinds" role="group" aria-label={words.kindLabel}>
        {KINDS.map((one) => (
          <button
            key={one}
            type="button"
            className="board__kind"
            aria-pressed={kind === one}
            onClick={() => {
              setKind(one);
              setTapped(undefined);
            }}
          >
            <KindIcon kind={one} />
            {words.kind[one]}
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
                <span>
                  {one.what
                    ? [one.title, one.byline, one.year, words.musicIs[one.what]].filter(Boolean).join(" · ")
                    : [one.title, one.year].filter(Boolean).join(", ")}
                </span>
              </button>
            ))}
          </div>
        </>
      )}
      {/* Two switches on one row, each with words that follow it: whether you have, and who sees it. */}
      <div className="board__switches">
        <Switch isOn={state === "done"} onChange={(isDone) => setState(isDone ? "done" : "want")}>
          {(state === "done" ? words.markDone : words.wantTo)[kind]}
        </Switch>
        {/* It is said for a screen reader as "Keep it to myself", and in words as who sees it now. */}
        <Switch isOn={isPrivate} onChange={setIsPrivate} name={words.keepPrivate}>
          {isPrivate ? words.whoSees.onlyYou : words.whoSees.linked}
        </Switch>
      </div>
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
