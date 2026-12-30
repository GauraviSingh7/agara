import { useState } from "react";

/** A poster or cover from another site. If it can't be loaded, what is under it shows instead. */
export function Picture({ src, className }: { src: string; className: string }) {
  const [isBroken, setIsBroken] = useState(false);
  if (isBroken) return null;
  // The title is always written next to it, so it says nothing by itself. The other site is not
  // told which page it is on.
  return (
    <img
      className={className}
      src={src}
      alt=""
      loading="lazy"
      referrerPolicy="no-referrer"
      onError={() => setIsBroken(true)}
    />
  );
}
