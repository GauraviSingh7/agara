import { useWords } from "../../voice/words";

/** Said when what is around the chat could not be loaded, with a way to ask again. */
export function LoadProblem({ onRetry }: { onRetry: () => void }) {
  const words = useWords().home;
  return (
    <div className="home__problem" role="alert">
      <p className="note note--problem">{words.failed}</p>
      <button type="button" className="button button--quiet button--inline" onClick={onRetry}>
        {words.tryAgain}
      </button>
    </div>
  );
}
