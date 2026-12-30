import { useCallback, useEffect, useState } from "react";
import { type LinkState, listLinks } from "./api";

/** Null until it has loaded. Asked for again when you come back to the page, as the other person
 * answers on their own phone. */
export function useLinks(): { links: LinkState[] | null; reload: () => Promise<void> } {
  const [links, setLinks] = useState<LinkState[] | null>(null);

  const reload = useCallback(async () => {
    try {
      setLinks(await listLinks());
    } catch {
      // What was there before is better than nothing.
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

  return { links, reload };
}
