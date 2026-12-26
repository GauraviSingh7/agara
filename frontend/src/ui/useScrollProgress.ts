import { useEffect, useRef, useState } from "react";

/**
 * How quickly the motion catches up with the scroll, in radians per second. Lower is lazier. At 6.5 it
 * is most of the way there in about a third of a second and fully settled in under a second.
 */
const STIFFNESS = 6.5;

/** Gentle at both ends: the flight starts slowly, speeds up, and eases into its last stretch. */
const smoothstep = (t: number) => t * t * (3 - 2 * t);

/**
 * How far through a tall element the page has scrolled, from 0 to 1, handed to `onProgress` on every
 * frame while it is changing, so the caller can move things directly.
 *
 * It does not write a CSS variable for the children to read. A variable set on a parent is inherited by
 * everything inside it, so each frame the browser would re-style all of those elements, which is
 * thousands when there are drawings made of dots. Moving the few elements that need it, one by one,
 * costs almost nothing.
 *
 * Three things make it smooth:
 * - The value does not jump with the scroll. It follows it through a critically damped spring, which
 *   speeds up and slows down gradually and never overshoots. It runs on elapsed time, so it is the same
 *   on a 60 and a 120 Hz screen, and the exact solution stays stable when a frame is late.
 * - What is written is eased again with a smoothstep, so the flight itself has no hard start or stop.
 * - Nothing is measured while scrolling. The element's place is worked out when the page or window
 *   changes size, and the scroll position alone gives the progress, so there is no forced layout.
 *
 * Nothing re-renders meanwhile: only the step, a whole number from 0 to steps - 1, is state. People who
 * prefer less motion get the element at rest.
 */
export function useScrollProgress<T extends HTMLElement>(
  steps: number,
  onProgress: (progress: number, root: T) => void,
) {
  const ref = useRef<T>(null);
  const [step, setStep] = useState(0);
  // The latest callback, without restarting the effect each time it is made again.
  const report = useRef(onProgress);
  report.current = onProgress;

  useEffect(() => {
    const node = ref.current;
    if (!node) return;
    if (window.matchMedia?.("(prefers-reduced-motion: reduce)").matches) {
      report.current(0, node);
      return;
    }

    let start = 0;
    let span = 1;
    let target = 0;
    let value = 0;
    let velocity = 0;
    let before = 0;
    let frame = 0;

    const write = () => report.current(smoothstep(value), node);

    const place = () => {
      start = node.getBoundingClientRect().top + window.scrollY;
      span = Math.max(node.offsetHeight - window.innerHeight, 1);
    };

    const aim = () => {
      target = Math.min(Math.max((window.scrollY - start) / span, 0), 1);
      setStep(Math.min(steps - 1, Math.floor(target * steps)));
    };

    const tick = (now: number) => {
      // Never step further than two 60 Hz frames, so a stall does not become a lurch.
      const dt = Math.min((now - before) / 1000, 1 / 30);
      before = now;
      // The closed-form step of a critically damped spring: exact, whatever the frame time.
      const offset = value - target;
      const decay = Math.exp(-STIFFNESS * dt);
      const carried = (velocity + STIFFNESS * offset) * dt;
      value = target + (offset + carried) * decay;
      velocity = (velocity - STIFFNESS * carried) * decay;

      const isSettled = Math.abs(value - target) < 0.0002 && Math.abs(velocity) < 0.002;
      if (isSettled) {
        value = target;
        velocity = 0;
      }
      write();
      frame = isSettled ? 0 : requestAnimationFrame(tick);
    };

    const wake = () => {
      aim();
      if (!frame) {
        before = performance.now();
        frame = requestAnimationFrame(tick);
      }
    };

    const remeasure = () => {
      place();
      wake();
    };

    place();
    aim();
    value = target;
    write();
    window.addEventListener("scroll", wake, { passive: true });
    window.addEventListener("resize", remeasure);
    const watcher = typeof ResizeObserver === "undefined" ? null : new ResizeObserver(remeasure);
    watcher?.observe(node);
    return () => {
      cancelAnimationFrame(frame);
      watcher?.disconnect();
      window.removeEventListener("scroll", wake);
      window.removeEventListener("resize", remeasure);
    };
  }, [steps]);

  return { ref, step };
}
