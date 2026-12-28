import { AppNav } from "../../ui/AppNav";
import { useWords } from "../../voice/words";
import { useBoard } from "../board/useBoard";
import { forgetMemory } from "../chat/api";
import { Archive } from "./Archive";
import { EmptyPage } from "./EmptyPage";
import { LoadProblem } from "./LoadProblem";
import { filesForPage } from "./memoryFiles";
import { useHome } from "./useHome";
import "./home.css";

/** What your people have told you, kept in a drawer of files. */
export function MemoriesPage() {
  const words = useWords().home;
  const { home, hasFailed, reload } = useHome();
  // What the people you are linked with have put up. The page still shows without it, if it cannot be read.
  const { board, reload: reloadBoard } = useBoard();
  const files = home ? filesForPage(home, board) : [];
  return (
    <>
      <AppNav />
      <main className="page">
        {hasFailed && !home && <LoadProblem onRetry={() => void reload()} />}
        {home &&
          (files.length > 0 ? (
            <Archive
              files={files}
              onForget={async (id) => {
                await forgetMemory(id);
                await Promise.all([reload(), reloadBoard()]);
              }}
            />
          ) : (
            <EmptyPage title={words.memories} body={words.memoriesEmpty} />
          ))}
      </main>
    </>
  );
}
