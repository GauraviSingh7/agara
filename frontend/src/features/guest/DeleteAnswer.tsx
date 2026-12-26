import { useState } from "react";
import { useWords } from "../../voice/words";
import { deleteReplies } from "./api";

interface DeleteAnswerProps {
  token: string;
  onDeleted: () => void;
}

/** Takes back everything she answered here, after asking once whether she is sure. */
export function DeleteAnswer({ token, onDeleted }: DeleteAnswerProps) {
  const words = useWords().guest;
  const [isAsking, setIsAsking] = useState(false);
  const [isBusy, setIsBusy] = useState(false);
  const [hasFailed, setHasFailed] = useState(false);

  async function remove() {
    setIsBusy(true);
    setHasFailed(false);
    try {
      await deleteReplies(token);
      onDeleted();
    } catch {
      setHasFailed(true);
      setIsBusy(false);
    }
  }

  if (!isAsking) {
    return (
      <button type="button" className="button button--plain" onClick={() => setIsAsking(true)}>
        {words.deleteAnswer}
      </button>
    );
  }
  return (
    <div className="stack">
      <h3 className="title">{words.deleteSure}</h3>
      <p>{words.deleteBody}</p>
      <button
        type="button"
        className="button button--main"
        disabled={isBusy}
        onClick={() => void remove()}
      >
        {words.deleteYes}
      </button>
      <button
        type="button"
        className="button button--quiet"
        disabled={isBusy}
        onClick={() => setIsAsking(false)}
      >
        {words.deleteNo}
      </button>
      {hasFailed && (
        <p className="note note--problem" role="alert">
          {words.deleteFailed}
        </p>
      )}
    </div>
  );
}
