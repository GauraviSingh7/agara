import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { AppNav } from "../../ui/AppNav";
import { LoadProblem } from "../home/LoadProblem";
import "../home/home.css";
import { AddItem } from "./AddItem";
import type { Item } from "./api";
import "./board.css";
import { MyCard } from "./MyCard";
import { useBoard } from "./useBoard";
import { useBoardWords } from "./words";

/** What you'd like to watch, read or go to, and what you thought of it. What others put up is in Explore. */
export function BoardPage() {
  const words = useBoardWords();
  const navigate = useNavigate();
  const { board, hasFailed, reload } = useBoard();
  const [state, setState] = useState<Item["state"]>("want");
  /** Just added as done, so its review is asked for at once. */
  const [justDone, setJustDone] = useState("");
  const mine = board?.items.filter((item) => item.state === state) ?? [];
  /** The question is written in the chat, and sent only when you say so. */
  const findTime = ({ kind, title }: Item) => (name: string) => {
    if (kind !== "film") navigate("/", { state: { draft: words.ask(kind, name, title) } });
  };

  return (
    <>
      <AppNav />
      <main className="page board">
        <section className="board__top">
          <div className="stack">
            <h1 className="title">{words.title}</h1>
            <p className="lede">{words.lede}</p>
            {/* What others have put up is the other half of the board, so it is here at the top. */}
            <Link to="/explore" className="button button--quiet button--inline board__explore">
              {words.seeTheirs} <span aria-hidden="true">→</span>
            </Link>
          </div>
          <AddItem
            onAdded={async (item) => {
              setState(item.state);
              setJustDone(item.state === "done" ? item.id : "");
              await reload();
            }}
          />
        </section>
        {hasFailed && <LoadProblem onRetry={() => void reload()} />}
        {board && (
          <>
            <section className="stack" aria-label={words.title}>
              <div className="board__tabs" role="group" aria-label={words.show}>
                {(["want", "done"] as const).map((one) => (
                  <button
                    key={one}
                    type="button"
                    className="board__tab"
                    aria-pressed={state === one}
                    onClick={() => setState(one)}
                  >
                    {words[one]} ({board.items.filter((item) => item.state === one).length})
                  </button>
                ))}
              </div>
              {mine.length === 0 && <p className="note">{state === "want" ? words.noWant : words.noDone}</p>}
              <ul className="board__list">
                {mine.map((item) => (
                  <MyCard
                    key={item.id}
                    item={item}
                    startsWithReview={item.id === justDone}
                    onChanged={reload}
                    onDone={() => setState("done")}
                    onFindTime={findTime(item)}
                    onTell={(draft) => navigate("/", { state: { draft } })}
                  />
                ))}
              </ul>
            </section>
          </>
        )}
      </main>
    </>
  );
}
