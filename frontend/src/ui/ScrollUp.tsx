import { useEffect, useState } from "react";
import "./scroll-up.css";

/** Back to the top of a long page. It is only there once a screen's worth has gone by. */
export function ScrollUp({ label }: { label: string }) {
  const [isShown, setIsShown] = useState(false);

  useEffect(() => {
    const look = () => setIsShown(window.scrollY > window.innerHeight);
    look();
    window.addEventListener("scroll", look, { passive: true });
    return () => window.removeEventListener("scroll", look);
  }, []);

  if (!isShown) return null;
  const isStill = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
  return (
    <button
      type="button"
      className="scroll-up"
      aria-label={label}
      title={label}
      onClick={() => window.scrollTo({ top: 0, behavior: isStill ? "instant" : "smooth" })}
    >
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M12 19V5M5 12l7-7 7 7" />
      </svg>
    </button>
  );
}
