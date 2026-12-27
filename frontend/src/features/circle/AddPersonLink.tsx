import { Link, useInRouterContext } from "react-router-dom";
import { useWords } from "../../voice/words";

/** From the chat to the form, with the name they just said filled in. */
export function AddPersonLink({ name }: { name?: string | null }) {
  const words = useWords().home;
  // The chat also runs on a page of its own, which has no other pages to go to.
  if (!useInRouterContext()) return null;
  return (
    <Link
      to={name ? `/people/new?name=${encodeURIComponent(name)}` : "/people/new"}
      className="button button--main"
    >
      {name ? words.addNamed(name) : words.addSomeone}
    </Link>
  );
}
