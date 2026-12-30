import { useNavigate } from "react-router-dom";
import { AppNav } from "../../ui/AppNav";
import { useWords } from "../../voice/words";
import { useBoard } from "../board/useBoard";
import { forgetMemory } from "../chat/api";
import { AddOne, Scrapbook } from "./Scrapbook";
import { EmptyPage } from "./EmptyPage";
import { LoadProblem } from "./LoadProblem";
import { filesForPage } from "./memoryFiles";
import { useHome } from "./useHome";
import "./home.css";

/** What your people have told you, kept like a family scrapbook. */
export function MemoriesPage() {
  const words = useWords().home;
  const { home, hasFailed, reload } = useHome();
  const navigate = useNavigate();
  const add = () => navigate("/", { state: { draft: words.memoriesAddDraft } });
  // What the people you are linked with have put up. The page still shows without it, if it cannot be read.
  const { board, hasFailed: hasNoBoard, reload: reloadBoard } = useBoard();
  // All the files at once: ones that came later would push the folder down the page.
  const isReady = home !== null && (board !== null || hasNoBoard);
  const files = isReady ? filesForPage(home, board) : [];
  return (
    <>
      <AppNav />
      <main className="page">
        {hasFailed && !home && <LoadProblem onRetry={() => void reload()} />}
        {isReady &&
          (files.length > 0 ? (
            <Scrapbook
              files={files}
              onForget={async (id) => {
                await forgetMemory(id);
                await Promise.all([reload(), reloadBoard()]);
              }}
              onAdd={add}
            />
          ) : (
            <EmptyPage title={words.memories} body={words.memoriesEmpty} doodle="heart">
              <AddOne onAdd={add} />
            </EmptyPage>
          ))}
      </main>
    </>
  );
}
