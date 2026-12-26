import { useEffect, useState, type CSSProperties } from "react";
import { useWords } from "../../voice/words";
import type { MemoryFile } from "./data";

/** A bundle of envelopes, one per person. Pick one and its note slides out, ready to read. */
export function Archive({ files }: { files: MemoryFile[] }) {
  const words = useWords().home;
  const [openId, setOpenId] = useState<string | undefined>(files[0]?.id);

  return (
    <section className="archive" aria-labelledby="archive-title">
      <header className="archive__head">
        <h2 id="archive-title" className="title">
          {words.memories}
        </h2>
        <p className="note">{words.memoriesBody}</p>
      </header>

      <div className="bundle">
        <ul className="envelopes">
          {files.map((file, index) => {
            const isOpen = file.id === openId;
            return (
              <li
                key={file.id}
                className={`envelope${isOpen ? " is-open" : ""}`}
                style={{ "--width": `${80 + index * 2.4}%` } as CSSProperties}
              >
                <button
                  type="button"
                  className="envelope__tab"
                  aria-pressed={isOpen}
                  aria-label={words.open(file.label)}
                  onClick={() => setOpenId(isOpen ? undefined : file.id)}
                >
                  <span aria-hidden="true">{file.label}</span>
                </button>
                <Note
                  file={file}
                  heading={words.record(index + 1, files.length)}
                  isOpen={isOpen}
                />
                <div className="envelope__front" aria-hidden="true" />
              </li>
            );
          })}
        </ul>
        <p className="bundle__base">
          {words.memories} / {words.files(files.length)}
        </p>
      </div>
    </section>
  );
}

/** The card inside an envelope. Only an open one is read out, and only it types itself. */
function Note({ file, heading, isOpen }: { file: MemoryFile; heading: string; isOpen: boolean }) {
  const typed = useTyped(file.text, isOpen);
  return (
    <article className="note-card" aria-hidden={!isOpen} inert={!isOpen}>
      <p className="note-card__head">{heading}</p>
      <p className="note-card__text" aria-hidden="true">
        {typed}
        {isOpen && <span className="note-card__caret" />}
      </p>
      {isOpen && <p className="sr-only">{file.text}</p>}
    </article>
  );
}

/** Reveals text a few letters at a time once opened. Less motion means all of it at once. */
function useTyped(text: string, isOn: boolean): string {
  const [count, setCount] = useState(text.length);
  useEffect(() => {
    if (!isOn || window.matchMedia?.("(prefers-reduced-motion: reduce)").matches) {
      setCount(text.length);
      return;
    }
    setCount(0);
    const timer = window.setInterval(() => {
      setCount((before) => {
        if (before >= text.length) {
          window.clearInterval(timer);
          return before;
        }
        return before + 2;
      });
    }, 22);
    return () => window.clearInterval(timer);
  }, [text, isOn]);
  return text.slice(0, count);
}
