import "./app-nav.css";

/**
 * The name and the line under it, with nothing to press: for the pages that people open without an account,
 * and the moments before one is open. They have no pages to go to, so there are no links here.
 */
export function BrandBar() {
  return (
    <header className="app-nav app-nav--plain">
      <span className="wordmark">agara</span>
    </header>
  );
}
