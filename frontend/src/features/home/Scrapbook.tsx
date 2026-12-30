import { useState, type CSSProperties } from "react";
import { Doodle, type DoodleKind } from "../../ui/Doodle";
import { whenOf } from "../../voice/when";
import { useWords } from "../../voice/words";
import type { TheirItem } from "../board/api";
import { addedOn } from "../board/dates";
import { useBoardWords } from "../board/words";
import type { MemoryFile } from "./data";

const PICTURES: DoodleKind[] = ["heart", "sun", "house", "cake", "phone", "plate"];
const TILTS = [-2, 1.5, -1, 2, -1.5, 1];

/**
 * What your people have told you, as a scrapbook: one taped page each, with who it is about in
 * handwriting. The words themselves are in plain type, so they are always easy to read.
 */
export function Scrapbook({
  files,
  onForget,
  onAdd,
}: {
  files: MemoryFile[];
  /** Tell the agent to forget a memory it really keeps. Only those pages get the button. */
  onForget?: (id: string) => Promise<void>;
  /** Go and tell the agent one more thing to remember. */
  onAdd?: () => void;
}) {
  const words = useWords().home;
  return (
    <section className="scrapbook" aria-labelledby="scrapbook-title">
      <header className="scrapbook__head">
        <h1 id="scrapbook-title" className="title">
          {words.memories}
        </h1>
        <p className="lede scrapbook__body">{words.memoriesBody}</p>
      </header>
      <ul className="scrapbook__pages">
        {files.map((file, index) => (
          <Page
            key={file.id}
            file={file}
            picture={PICTURES[index % PICTURES.length]!}
            tilt={TILTS[index % TILTS.length]!}
            onForget={file.canForget || file.told ? onForget : undefined}
          />
        ))}
      </ul>
      {onAdd && <AddOne onAdd={onAdd} />}
    </section>
  );
}

/** A blank page at the end, always: one more little thing goes to your agent. */
export function AddOne({ onAdd }: { onAdd: () => void }) {
  const words = useWords().home;
  return (
    <div className="add-one">
      <Doodle kind="heart" className="add-one__doodle" />
      <p className="add-one__hint">{words.memoriesAddHint}</p>
      <button type="button" className="button button--warm button--inline" onClick={onAdd}>
        {words.memoriesAdd}
      </button>
    </div>
  );
}

function Page({
  file,
  picture,
  tilt,
  onForget,
}: {
  file: MemoryFile;
  picture: DoodleKind;
  tilt: number;
  onForget?: (id: string) => Promise<void>;
}) {
  const chatWords = useWords().chat;
  const [hasFailed, setHasFailed] = useState(false);
  const isReal = Boolean(file.told || file.wrote || file.board || file.next);
  const forgetOne = (id: string) => {
    setHasFailed(false);
    onForget?.(id).catch(() => setHasFailed(true));
  };
  return (
    <li className="page-frame" aria-label={file.label} style={{ "--tilt": `${tilt}deg` } as CSSProperties}>
      <span className="page-frame__tape" aria-hidden="true" />
      <div className="page-frame__top">
        <Doodle kind={picture} className="page-frame__doodle" />
        <p className="page-frame__who" aria-hidden="true">
          {file.label}
        </p>
      </div>
      {isReal ? (
        <FileParts file={file} canForget={Boolean(onForget)} onForget={forgetOne} />
      ) : (
        <>
          <p className="page-frame__text">{file.text}</p>
          {onForget && file.canForget && (
            <button
              type="button"
              className="button button--quiet button--inline page-frame__forget"
              aria-label={chatWords.memory.forgetThis(file.text)}
              onClick={() => forgetOne(file.id)}
            >
              {chatWords.memory.forget}
            </button>
          )}
        </>
      )}
      {hasFailed && (
        <p className="note note--problem" role="alert">
          {chatWords.failed}
        </p>
      )}
    </li>
  );
}

/** A person's page: what you told your agent, what they put on their board, and when you next talk. */
function FileParts({
  file,
  canForget,
  onForget,
}: {
  file: MemoryFile;
  canForget: boolean;
  onForget: (id: string) => void;
}) {
  const words = useWords();
  const forget = words.chat.memory;
  const board = file.board ?? [];
  const parts = [
    { title: words.home.memoryWrote, lines: file.wrote ?? [] },
    { title: words.home.memoryTold, lines: file.told ?? [] },
  ];
  return (
    <div className="page-frame__parts">
      {parts
        .filter((part) => part.lines.length > 0)
        .map((part) => (
          <section key={part.title} className="page-frame__part">
            <h3 className="page-frame__subhead">{part.title}</h3>
            <ul className="page-frame__list">
              {part.lines.map((one) => (
                <li key={one.id} className="page-frame__line">
                  <span>{one.text}</span>
                  {canForget && (
                    <button
                      type="button"
                      className="button button--quiet button--inline page-frame__forget"
                      aria-label={forget.forgetThis(one.text)}
                      onClick={() => onForget(one.id)}
                    >
                      {forget.forget}
                    </button>
                  )}
                </li>
              ))}
            </ul>
          </section>
        ))}
      {board.length > 0 && (
        <section className="page-frame__part">
          <h3 className="page-frame__subhead">{words.home.memoryBoard(file.label)}</h3>
          <ul className="page-frame__list">
            {board.map((item) => (
              <BoardLine key={item.id} item={item} />
            ))}
          </ul>
        </section>
      )}
      {file.next && (
        <p className="page-frame__line">
          {(file.next.isMeeting ? words.home.memoryNextMeeting : words.home.memoryNext)(
            whenOf(file.next.at, words.locale),
          )}
        </p>
      )}
    </div>
  );
}

/** One thing they put on their board: what it is, how they rated it, and who it is for. */
function BoardLine({ item }: { item: TheirItem }) {
  const words = useBoardWords();
  const { locale } = useWords();
  const isDone = item.state === "done";
  const stars = isDone && item.rating ? "★".repeat(item.rating) + "☆".repeat(5 - item.rating) : "";
  const added = addedOn(item.created_at, locale);
  return (
    <li className="page-frame__line page-frame__line--board">
      <span>{(isDone ? words.memoryDid : words.memoryWant)[item.kind](item.title)}</span>
      {(stars || item.dedicated_to || added) && (
        <span className="page-frame__meta">
          {[stars, item.dedicated_to && words.forName(item.dedicated_to), added].filter(Boolean).join(" · ")}
        </span>
      )}
      {isDone && item.review && <span className="page-frame__meta">“{item.review}”</span>}
    </li>
  );
}
