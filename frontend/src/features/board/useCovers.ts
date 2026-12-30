import { useEffect, useState } from "react";
import type { Kind } from "./api";
import { type Cover, findCovers } from "./covers";

/** Long enough that a title is not looked up at every letter. */
const PAUSE = 500;

/** Films or books by this name, to pick from. Null while they are being looked for. */
export function useCovers(kind: Kind, title: string): Cover[] | null {
  const asked = `${kind} ${title}`;
  const [found, setFound] = useState<{ asked: string; covers: Cover[] }>();

  useEffect(() => {
    let isCurrent = true;
    const timer = setTimeout(async () => {
      const covers = await findCovers(kind, title);
      if (isCurrent) setFound({ asked, covers });
    }, PAUSE);
    return () => {
      isCurrent = false;
      clearTimeout(timer);
    };
  }, [asked, kind, title]);

  return found?.asked === asked ? found.covers : null;
}
