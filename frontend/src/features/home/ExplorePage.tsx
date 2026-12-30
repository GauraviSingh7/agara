import { useNavigate } from "react-router-dom";
import { AppNav } from "../../ui/AppNav";
import { useWords } from "../../voice/words";
import type { TheirItem } from "../board/api";
import { TheirActions } from "../board/TheirActions";
import { useBoard } from "../board/useBoard";
import { type BoardWords, useBoardWords } from "../board/words";
import { Coverflow } from "./Coverflow";
import type { CoverTone, Recommendation } from "./data";
import { EmptyPage } from "./EmptyPage";
import { LoadProblem } from "./LoadProblem";
import { useHome } from "./useHome";
import "./home.css";

const TONES: CoverTone[] = ["ink", "rust", "blue", "red"];

/**
 * What the people you're linked with have on their boards: what they watched and thought of it, and
 * what they would like to do. Asking for a time goes back to the chat, with it written out.
 */
export function ExplorePage() {
  const words = useWords().home;
  const boardWords = useBoardWords();
  const navigate = useNavigate();
  const { board, hasFailed: boardFailed, reload: reloadBoard } = useBoard();
  // Only for the samples, which are shown while nobody has put anything up.
  const { home, hasFailed: homeFailed, reload: reloadHome } = useHome();
  const theirs = board?.shared ?? [];
  const ask = (draft: string) => navigate("/", { state: { draft } });

  const content = () => {
    if (theirs.length > 0) {
      return (
        <Coverflow
          items={theirs.map((item, at) => asCover(item, at, boardWords))}
          action={({ id }) => {
            const item = theirs.find((one) => one.id === id);
            return item && board && <TheirActions key={id} item={item} board={board} onChanged={reloadBoard} onAsk={ask} />;
          }}
        />
      );
    }
    if (!board || !home) return null;
    if (home.recommendations.length === 0) return <EmptyPage title={words.talkAbout} body={words.exploreEmpty} doodle="sun" />;
    return (
      <Coverflow
        items={home.recommendations}
        action={({ from }) => (
          <div className="flow__cta">
            <button
              type="button"
              className="button button--main button--inline"
              onClick={() => ask(words.scheduleLine(from))}
            >
              {words.scheduleWith(from)}
            </button>
          </div>
        )}
      />
    );
  };

  return (
    <>
      <AppNav />
      <main className="page">
        {((boardFailed && !board) || (homeFailed && !home && theirs.length === 0)) && (
          <LoadProblem onRetry={() => void Promise.all([reloadBoard(), reloadHome()])} />
        )}
        {content()}
      </main>
    </>
  );
}

function asCover(item: TheirItem, at: number, words: BoardWords): Recommendation {
  const stars = item.rating ? "★".repeat(item.rating) + "☆".repeat(5 - item.rating) : "";
  return {
    ...item,
    byline: item.byline ?? "",
    from: item.nickname,
    line:
      item.state === "want"
        ? [words.theyWant[item.kind](item.nickname), item.dedicated_to && words.forName(item.dedicated_to)]
            .filter(Boolean)
            .join("\n")
        : [
            words.theyDid[item.kind](item.nickname),
            item.dedicated_to && words.forName(item.dedicated_to),
            stars,
            item.review && `“${item.review}”`,
          ]
            .filter(Boolean)
            .join("\n"),
    tone: TONES[at % TONES.length] ?? "ink",
  };
}
