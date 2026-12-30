import { useState } from "react";
import { HttpError } from "../../voice/http";
import { useBoardWords } from "./words";

/** Runs one change at a time, then shows the board as it is now, or says what went wrong. */
export function useSaving(onChanged?: () => Promise<void>) {
  const words = useBoardWords();
  const [isBusy, setIsBusy] = useState(false);
  const [problem, setProblem] = useState("");

  /** True when it was saved. */
  const save = async (change: () => Promise<unknown>): Promise<boolean> => {
    setIsBusy(true);
    setProblem("");
    try {
      await change();
      await onChanged?.();
      return true;
    } catch (error) {
      setProblem((error instanceof HttpError && error.message) || words.failed);
      return false;
    } finally {
      setIsBusy(false);
    }
  };

  return { isBusy, problem, save };
}
