import { useState } from "react";
import { HttpError } from "../../voice/http";
import { useWords } from "../../voice/words";
import { deleteThought } from "./api";

interface DeleteThoughtProps {
  thoughtId: string;
  onDeleted: () => void;
}

/** Deletes a thought for everyone, after asking once. */
export function DeleteThought({ thoughtId, onDeleted }: DeleteThoughtProps) {
  const words = useWords();
  const [isAsking, setIsAsking] = useState(false);
  const [isBusy, setIsBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);

  async function remove() {
    setIsBusy(true);
    setProblem(null);
    try {
      await deleteThought(thoughtId);
      onDeleted();
    } catch (error) {
      setProblem((error instanceof HttpError && error.message) || words.chat.failed);
      setIsBusy(false);
    }
  }

  if (!isAsking) {
    return (
      <button type="button" className="button button--plain" onClick={() => setIsAsking(true)}>
        {words.chat.deleteThought}
      </button>
    );
  }
  return (
    <div className="stack">
      <p>{words.chat.deleteThoughtBody}</p>
      <button
        type="button"
        className="button button--quiet"
        disabled={isBusy}
        onClick={() => void remove()}
      >
        {words.guest.deleteYes}
      </button>
      <button
        type="button"
        className="button button--plain"
        disabled={isBusy}
        onClick={() => setIsAsking(false)}
      >
        {words.guest.deleteNo}
      </button>
      {problem && (
        <p className="note note--problem" role="alert">
          {problem}
        </p>
      )}
    </div>
  );
}
