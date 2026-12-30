import { useState } from "react";
import { useNavigate } from "react-router-dom";
import type { DemoPerson } from "./visit";
import { LINES, useDemoWords } from "./words";
import "./demo.css";

interface Props {
  people: DemoPerson[];
  /** Whose app is on screen. */
  current: string;
  /** Without an id, everything starts again. */
  onBe: (id?: string) => Promise<void>;
  /** To the first page, where you can sign in. */
  onExit: () => Promise<void>;
}

/** Over every page of the demo: who you are in it, and what there is to try. */
export function DemoBar({ people, current, onBe, onExit }: Props) {
  const words = useDemoWords();
  const navigate = useNavigate();
  const [isOpen, setIsOpen] = useState(false);
  const isVisitor = people[0]?.id === current;

  const be = async (id?: string) => {
    navigate("/");
    await onBe(id);
  };
  const go = (to: string, draft?: string) => {
    setIsOpen(false);
    navigate(to, draft ? { state: { draft } } : undefined);
  };

  return (
    <aside className="demo" aria-label={words.label}>
      <div className="demo__bar">
        <p className="demo__about">
          <strong>{words.label}</strong> {words.about}
        </p>
        <ul className="demo__people">
          {people.map(({ id, name }) => (
            <li key={id}>
              <button
                type="button"
                className="demo__person"
                aria-pressed={id === current}
                onClick={() => id !== current && void be(id)}
              >
                {name}
              </button>
            </li>
          ))}
        </ul>
        {/* The lines name the visitor's own people. */}
        {isVisitor && (
          <button
            type="button"
            className="demo__try"
            aria-expanded={isOpen}
            onClick={() => setIsOpen(!isOpen)}
          >
            {words.tryTitle}
          </button>
        )}
        <button type="button" className="demo__again" onClick={() => void be()}>
          {words.again}
        </button>
        <button type="button" onClick={() => void onExit()}>
          {words.exit}
        </button>
      </div>
      {isVisitor && isOpen && (
        <div className="demo__ideas">
          <p>{words.tryNote}</p>
          <ul>
            {LINES.map(({ say, why }) => (
              <li key={say}>
                <button type="button" className="demo__idea" onClick={() => go("/", say)}>
                  <span>“{say}”</span>
                  <small>{words[why]}</small>
                </button>
              </li>
            ))}
            <li>
              <button type="button" className="demo__idea" onClick={() => go("/board")}>
                <span>{words.watch}</span>
                <small>{words.watchNote}</small>
              </button>
            </li>
            <li>
              <button type="button" className="demo__idea" onClick={() => go("/explore")}>
                <span>{words.explore}</span>
                <small>{words.exploreNote}</small>
              </button>
            </li>
          </ul>
        </div>
      )}
    </aside>
  );
}
