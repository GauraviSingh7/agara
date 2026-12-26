import { useEffect, useState } from "react";
import { loadHome, type Home } from "./data";

/** The home screen's content, or null for the first moment while it loads. */
export function useHome(): Home | null {
  const [home, setHome] = useState<Home | null>(null);
  useEffect(() => {
    let isCurrent = true;
    void loadHome(new Date()).then((loaded) => {
      if (isCurrent) setHome(loaded);
    });
    return () => {
      isCurrent = false;
    };
  }, []);
  return home;
}
