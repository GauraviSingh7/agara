/**
 * Opens the chat on its own, until the shared app has its home screen.
 *
 * /chat.html is Om, and /chat.html?as=riya is Riya, so two windows can talk to each other.
 * Add &lang=hi for Hindi, or the first two letters of another language.
 */
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { setSignedInHeaders } from "../../voice/http";
import { WordsProvider } from "../../voice/words";
import { appWordsFor, fetchAppWords } from "../../voice/words/app";
import "../../styles/index.css";
import { ChatScreen } from "./ChatScreen";

const query = new URLSearchParams(location.search);
setSignedInHeaders(() => ({ "X-Demo-User": query.get("as") ?? "om" }));

const language = query.get("lang") ?? "en";
await fetchAppWords(language);
const words = appWordsFor(language);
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
