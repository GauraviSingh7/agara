import type { CSSProperties } from "react";
import { Artwork } from "./Artwork";
import "./tile.css";

export type TileKind = "spiral" | "avatar" | "leaf" | "cover" | "haze" | "note" | "envelope" | "rings";

/**
 * A small picture, drawn from shapes, for scattering around a page. They stand in for photographs:
 * the page lays them out by size and tilt, so a photo can take the place of any of them.
 */
/** What a page needs to move a tile: which way it flies, and how far. */
export interface Flight {
  dx: number;
  dy: number;
  depth: number;
  narrowDx: number;
  narrowDy: number;
}

export function Tile({
  kind,
  className = "",
  style,
  fly,
}: {
  kind: TileKind;
  className?: string;
  style?: CSSProperties;
  fly?: Flight;
}) {
  return (
    <div
      className={`tile tile--${kind} ${kind === "haze" ? "haze haze--day" : ""} ${className}`}
      style={style}
      aria-hidden="true"
      {...(fly && {
        "data-fly": "tile",
        "data-dx": fly.dx,
        "data-dy": fly.dy,
        "data-depth": fly.depth,
        "data-narrow-dx": fly.narrowDx,
        "data-narrow-dy": fly.narrowDy,
      })}
    >
      {kind === "spiral" && <Artwork hasTag={false} />}
      {kind === "avatar" && <span className="tile__initial">D</span>}
      {kind === "leaf" && (
        <>
          <span className="tile__band">Sunday</span>
          <span className="tile__day">27</span>
        </>
      )}
      {kind === "cover" && (
        <>
          <span className="tile__small">Film</span>
          <span className="tile__title">The Lunchbox</span>
        </>
      )}
      {kind === "note" && (
        <>
          <span className="tile__small">Note 3 / 8</span>
          <span className="tile__mono">Meera&rsquo;s birthday is tomorrow. She liked the voice note more than the gift.</span>
        </>
      )}
      {kind === "envelope" && <span className="tile__tab">Meera</span>}
      {kind === "rings" &&
        [46, 34, 22, 10].map((radius) => <b key={radius} style={{ inset: `${50 - radius}%` }} />)}
    </div>
  );
}
