import { useMemo } from "react";
import "./artwork.css";

/**
 * A plate for the sign-in page: a spiral of black dots on burnt orange, after the cover of an art
 * magazine. It is drawn from a formula, so it stays sharp at any size and weighs almost nothing.
 * A photograph can take its place without any change to the page around it.
 */
export function Artwork({ hasTag = true, hasSun = true }: { hasTag?: boolean; hasSun?: boolean }) {
  const dots = useMemo(spiral, []);
  return (
    <div className="artwork" aria-hidden="true">
      <svg className="artwork__spiral" viewBox="0 0 800 1000" preserveAspectRatio="xMidYMid slice">
        {dots.map(({ x, y, r }, index) => (
          <circle key={index} cx={x} cy={y} r={r} />
        ))}
      </svg>
      {hasSun && <span className="artwork__sun" />}
      {hasTag && <span className="artwork__tag">Nº 01</span>}
    </div>
  );
}

/** One arm of dots that swells and thins, with room between the turns. Seeded, so it never jitters. */
function spiral(): { x: number; y: number; r: number }[] {
  let seed = 7;
  const random = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  const turns = 5.4 * Math.PI;
  const dots: { x: number; y: number; r: number }[] = [];
  for (let t = 0.5; t < turns; t += 0.032) {
    const radius = 14 + t * 21;
    const across = Math.round(2.4 * Math.sin((t / turns) * Math.PI) + 0.8);
    for (let k = -across; k <= across; k++) {
      const ring = radius + k * 9 + (random() - 0.5) * 2;
      dots.push({
        x: Number((420 + Math.cos(t) * ring).toFixed(1)),
        y: Number((520 + Math.sin(t) * ring * 1.12).toFixed(1)),
        r: Number((2 + random() * 2).toFixed(1)),
      });
    }
  }
  return dots;
}
