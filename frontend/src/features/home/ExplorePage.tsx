import { useNavigate } from "react-router-dom";
import { AppNav } from "../../ui/AppNav";
import { useWords } from "../../voice/words";
import { Coverflow } from "./Coverflow";
import { EmptyPage } from "./EmptyPage";
import { LoadProblem } from "./LoadProblem";
import { useHome } from "./useHome";
import "./home.css";

/** Books and films people have suggested. Asking for a call goes back to the chat, with it written out. */
export function ExplorePage() {
  const words = useWords().home;
  const navigate = useNavigate();
  const { home, hasFailed, reload } = useHome();
  return (
    <>
      <AppNav />
      <main className="page">
        {hasFailed && !home && <LoadProblem onRetry={() => void reload()} />}
        {home &&
          (home.recommendations.length > 0 ? (
            <Coverflow
              items={home.recommendations}
              onSchedule={(name) => navigate("/", { state: { draft: words.scheduleLine(name) } })}
            />
          ) : (
            <EmptyPage title={words.talkAbout} body={words.exploreEmpty} doodle="sun" />
          ))}
      </main>
    </>
  );
}
