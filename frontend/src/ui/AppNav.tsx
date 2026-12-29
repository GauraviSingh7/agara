import { Link, useLocation } from "react-router-dom";
import { Bell } from "../features/alerts/Bell";
import { useWords } from "../voice/words";
import "./app-nav.css";

/** The pages, in the order they appear in the bar. */
const LINKS = [
  { to: "/", key: "home" },
  { to: "/explore", key: "explore" },
  { to: "/board", key: "board" },
  { to: "/memories", key: "memories" },
  { to: "/settings", key: "settings" },
] as const;

/**
 * The bar across the top of every signed-in page. It stays in view while you scroll, and on a
 * narrow screen the links scroll sideways in their own row rather than wrapping.
 */
export function AppNav() {
  const words = useWords().home;
  const { pathname } = useLocation();
  const label = (key: (typeof LINKS)[number]["key"]) => (key === "settings" ? words.settings : words.nav[key]);

  return (
    <header className="app-nav">
      <Link to="/" className="wordmark">
        agara
      </Link>
      <nav aria-label={words.nav.main}>
        <ul className="app-nav__links">
          {LINKS.map(({ to, key }) => (
            <li key={key}>
              <Link to={to} className="app-nav__link" aria-current={pathname === to ? "page" : undefined}>
                {label(key)}
              </Link>
            </li>
          ))}
        </ul>
      </nav>
      <Bell />
    </header>
  );
}
