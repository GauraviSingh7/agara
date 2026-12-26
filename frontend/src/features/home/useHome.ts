import { useCallback, useEffect, useState } from "react";
import { loadHome, type Home } from "./data";

export interface HomeState {
  /** Null until it has loaded once. */
  home: Home | null;
  hasFailed: boolean;
  reload: () => Promise<void>;
}

/** What is around the chat. It is asked for again whenever something new is in the chat. */
export function useHome(): HomeState {
  const [home, setHome] = useState<Home | null>(null);
  const [hasFailed, setHasFailed] = useState(false);

  const reload = useCallback(async () => {
    try {
      setHome(await loadHome());
      setHasFailed(false);
    } catch {
      // What was there before is better than nothing.
      setHasFailed(true);
    }
  }, []);

  useEffect(() => {
    void reload();
  }, [reload]);

  return { home, hasFailed, reload };
}
