import { useState, type CSSProperties } from "react";
import { Doodle, type DoodleKind } from "../../ui/Doodle";
import { useWords } from "../../voice/words";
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
            onForget={file.canForget ? onForget : undefined}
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
  return (
    <li className="page-frame" aria-label={file.label} style={{ "--tilt": `${tilt}deg` } as CSSProperties}>
      <span className="page-frame__tape" aria-hidden="true" />
      <div className="page-frame__top">
        <Doodle kind={picture} className="page-frame__doodle" />
        <p className="page-frame__who" aria-hidden="true">
          {file.label}
        </p>
      </div>
      <p className="page-frame__text">{file.text}</p>
      {onForget && (
        <button
          type="button"
          className="button button--quiet button--inline page-frame__forget"
          aria-label={chatWords.memory.forgetThis(file.text)}
          onClick={() => {
            setHasFailed(false);
            onForget(file.id).catch(() => setHasFailed(true));
          }}
        >
          {chatWords.memory.forget}
        </button>
      )}
      {hasFailed && (
        <p className="note note--problem" role="alert">
          {chatWords.failed}
        </p>
      )}
    </li>
  );
}
