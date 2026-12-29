/**
 * Opens the chat on its own, until the shared app has its home screen.
 *
 * /chat.html is Om, and /chat.html?as=riya is Riya, so two windows can talk to each other.
 * Add &lang=hi for Hindi, &lang=mr for Marathi, &lang=pa for Punjabi or &lang=bn for Bengali.
 */
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { setSignedInHeaders } from "../../voice/http";
import { WordsProvider } from "../../voice/words";
import { appWordsFor } from "../../voice/words/app";
import "../../styles/index.css";
import { ChatScreen } from "./ChatScreen";

const query = new URLSearchParams(location.search);
setSignedInHeaders(() => ({ "X-Demo-User": query.get("as") ?? "om" }));

const words = appWordsFor(query.get("lang") ?? "en");
document.documentElement.lang = words.locale;
const root = document.getElementById("root");
if (root) {
  createRoot(root).render(
    <StrictMode>
      <WordsProvider value={words}>
        <main className="chat-page">
          <ChatScreen />
        </main>
      </WordsProvider>
    </StrictMode>,
  );
}
