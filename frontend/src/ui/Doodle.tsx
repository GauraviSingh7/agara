/**
 * Small hand-drawn pictures: round ends, slightly wobbly lines, warm colours. They only decorate,
 * so screen readers skip them.
 */
export type DoodleKind = "heart" | "house" | "phone" | "cake" | "plate" | "sun";

const PATHS: Record<DoodleKind, { d: string; fill?: string }[]> = {
  heart: [
    {
      d: "M32 52c-9-7-20-14-20-26 0-7 5-12 11-12 4 0 7 2 9 6 2-4 5-6 9-6 6 0 11 5 11 12 0 12-11 19-20 26z",
      fill: "var(--color-rose-soft)",
    },
  ],
  house: [
    { d: "M12 30 32 13l20 17", fill: "none" },
    { d: "M17 27v24h30V27", fill: "var(--color-orange-soft)" },
    { d: "M28 51V39h8v12" },
  ],
  phone: [
    {
      d: "M20 11c3-1 6 0 7 3l3 8c1 2 0 4-2 5l-3 2c2 6 6 10 12 12l2-3c1-2 3-3 5-2l8 3c3 1 4 4 3 7-2 6-8 9-14 7C29 49 15 35 13 23c-1-6 2-11 7-12z",
      fill: "var(--color-sage-soft)",
    },
  ],
  cake: [
    { d: "M14 50V33c0-2 2-4 4-4h28c2 0 4 2 4 4v17", fill: "var(--color-rose-soft)" },
    { d: "M10 50h44" },
    { d: "M14 39c4 3 8 3 12 0s8-3 12 0 8 3 12 0" },
    { d: "M32 29v-7M32 15c-2 2-2 4 0 5 2-1 2-3 0-5z" },
  ],
  plate: [
    { d: "M32 50c10 0 18-8 18-18s-8-18-18-18-18 8-18 18 8 18 18 18z", fill: "var(--color-orange-soft)" },
    { d: "M32 42c5 0 10-4 10-10s-5-10-10-10-10 4-10 10 5 10 10 10z" },
    { d: "M8 16v14M5 16v8c0 3 6 3 6 0v-8M58 16c-4 2-4 10 0 14v20" },
  ],
  sun: [
    { d: "M32 42c6 0 10-4 10-10s-4-10-10-10-10 4-10 10 4 10 10 10z", fill: "var(--color-orange-soft)" },
    { d: "M32 10v5M32 49v5M10 32h5M49 32h5M16 16l4 4M44 44l4 4M48 16l-4 4M20 44l-4 4" },
  ],
};

export function Doodle({ kind, className }: { kind: DoodleKind; className?: string }) {
  return (
    <svg
      className={`doodle${className ? ` ${className}` : ""}`}
      viewBox="0 0 64 64"
      aria-hidden="true"
      focusable="false"
    >
      {PATHS[kind].map(({ d, fill }, index) => (
        <path
          key={index}
          d={d}
          fill={fill ?? "none"}
          stroke="var(--color-ink)"
          strokeWidth="2.6"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      ))}
    </svg>
  );
}
