import { AppNav } from "../../ui/AppNav";
import { useWords } from "../../voice/words";
import { forgetMemory } from "../chat/api";
import { Scrapbook } from "./Scrapbook";
import { EmptyPage } from "./EmptyPage";
import { LoadProblem } from "./LoadProblem";
import { useHome } from "./useHome";
import "./home.css";

/** What your people have told you, kept like a family scrapbook. */
export function MemoriesPage() {
  const words = useWords().home;
  const { home, hasFailed, reload } = useHome();
  return (
    <>
      <AppNav />
      <main className="page">
        {hasFailed && !home && <LoadProblem onRetry={() => void reload()} />}
        {home &&
          (home.memories.length > 0 ? (
            <Scrapbook
              files={home.memories}
              onForget={async (id) => {
                await forgetMemory(id);
                await reload();
              }}
            />
          ) : (
            <EmptyPage title={words.memories} body={words.memoriesEmpty} />
          ))}
      </main>
    </>
  );
}
