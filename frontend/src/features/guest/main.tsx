import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "../../styles/index.css";
import { ErrorBoundary } from "../../ui/ErrorBoundary";
import { GuestPage } from "./GuestPage";

const token = decodeURIComponent(location.pathname.split("/")[2] ?? "");
const root = document.getElementById("root");
if (root) {
  createRoot(root).render(
    <StrictMode>
      <ErrorBoundary>
        <GuestPage token={token} firstLanguage={document.documentElement.lang} />
      </ErrorBoundary>
    </StrictMode>,
  );
}
