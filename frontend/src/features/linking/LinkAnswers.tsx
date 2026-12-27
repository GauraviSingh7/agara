import { Link } from "react-router-dom";
import { useLinks } from "./useLinks";
import { useLinkWords } from "./words";
import "./linking.css";

/** At the top of home: someone answered your invite, and waits for you to say that it is them. */
export function LinkAnswers() {
  const words = useLinkWords();
  const { links } = useLinks();
  const answered = links?.filter((link) => link.state === "answered") ?? [];
  if (answered.length === 0) return null;
  return (
    <ul className="link-answers">
      {answered.map((link) => (
        <li key={link.person_id}>
          <p>{words.answered(link.answered_name ?? "")}</p>
          <Link to={`/people/${link.person_id}`} className="button button--main button--inline">
            {words.see}
          </Link>
        </li>
      ))}
    </ul>
  );
}
