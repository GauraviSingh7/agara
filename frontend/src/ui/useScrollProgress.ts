import { useEffect, useRef, useState } from "react";

/**
 * How far through a tall element the page has scrolled, from 0 to 1, written to the element as
 * the CSS variable --p so its children can move with it. Nothing re-renders while scrolling:
 * only the step, a whole number from 0 to steps - 1, is state. People who prefer less motion get
 * the element at rest, halfway through.
 */
export function useScrollProgress<T extends HTMLElement>(steps: number) {
  const ref = useRef<T>(null);
  const [step, setStep] = useState(0);

  useEffect(() => {
    const node = ref.current;
    if (!node) return;
    if (window.matchMedia?.("(prefers-reduced-motion: reduce)").matches) {
      node.style.setProperty("--p", "0.3");
      return;
    }
    let frame = 0;
    const update = () => {
      frame = 0;
      const { top, height } = node.getBoundingClientRect();
      const span = Math.max(height - window.innerHeight, 1);
      const progress = Math.min(Math.max(-top / span, 0), 1);
      node.style.setProperty("--p", progress.toFixed(4));
      setStep(Math.min(steps - 1, Math.floor(progress * steps)));
    };
    const onScroll = () => {
      if (!frame) frame = requestAnimationFrame(update);
    };
    update();
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll);
    return () => {
      cancelAnimationFrame(frame);
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", onScroll);
    };
  }, [steps]);

  return { ref, step };
}
