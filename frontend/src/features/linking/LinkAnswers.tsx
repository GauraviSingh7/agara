import { Link } from "react-router-dom";
import type { LinkState } from "./api";
import { useLinkWords } from "./words";
import "./linking.css";

/** The invites that someone has answered and that wait for you to say that it is them. */
export function answeredInvites(links: LinkState[] | null): LinkState[] {
  return links?.filter((link) => link.state === "answered") ?? [];
}

/**
 * Rows for the top of Updates: someone answered your invite. Each has a red dot, as it waits for you,
 * and goes when you have said who it is.
 */
export function AnsweredRows({ answered }: { answered: LinkState[] }) {
  const words = useLinkWords();
  return (
    <>
      {answered.map((link) => (
        <li key={link.person_id} className="row row--split link-answer">
          <span className="link-answer__text">
            <span className="link-answer__dot" aria-hidden="true" />
            <span className="row__title">{words.answered(link.answered_name ?? "")}</span>
          </span>
          <Link to={`/people/${link.person_id}`} className="button button--main button--inline">
            {words.see}
          </Link>
        </li>
      ))}
    </>
  );
}
