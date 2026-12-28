import { useCallback, useEffect, useState } from "react";
import { type Board, loadBoard } from "./api";

/** Asked for again when you come back to the page, as others share and answer on their own phones. */
export function useBoard() {
  /** Null until it has loaded once. */
  const [board, setBoard] = useState<Board | null>(null);
  const [hasFailed, setHasFailed] = useState(false);

  const reload = useCallback(async () => {
    try {
      setBoard(await loadBoard());
      setHasFailed(false);
    } catch {
      setHasFailed(true);
    }
  }, []);

  useEffect(() => {
    const look = () => {
      if (document.visibilityState === "visible") void reload();
    };
    void reload();
    document.addEventListener("visibilitychange", look);
    return () => document.removeEventListener("visibilitychange", look);
  }, [reload]);

  return { board, hasFailed, reload };
}
