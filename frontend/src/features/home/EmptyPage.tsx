import type { ReactNode } from "react";
import { Doodle, type DoodleKind } from "../../ui/Doodle";

/** What a page says while there is nothing on it yet, in place of anything made up. Warmly, with a picture. */
export function EmptyPage({
  title,
  body,
  doodle = "house",
  children,
}: {
  title: string;
  body: string;
  doodle?: DoodleKind;
  /** Something to do about it, such as a button. */
  children?: ReactNode;
}) {
  return (
    <section className="empty">
      <span className="empty__picture">
        <Doodle kind={doodle} />
      </span>
      <h1 className="title">{title}</h1>
      <p className="lede">{body}</p>
      {children}
    </section>
  );
}
