import { useCallback, useState } from "react";
import { Link } from "react-router-dom";
import { useWords } from "../../voice/words";
import { ChatScreen, type Draft } from "../chat/ChatScreen";
import { Archive } from "./Archive";
import { Coverflow } from "./Coverflow";
import { Notebook } from "./Notebook";
import { PeopleWheel } from "./PeopleWheel";
import { UpNext } from "./UpNext";
import { useHome } from "./useHome";
import "./home.css";

interface HomeProps {
  name: string;
  agentName: string;
}

/** Where you land: who to talk to, what is coming up, and your agent beside it. */
export function Home({ name, agentName }: HomeProps) {
  const words = useWords().home;
  const { home, hasFailed, reload } = useHome();
  const [draft, setDraft] = useState<Draft>();

  // A new id each time, so asking for the same line twice still fills the box twice.
  const say = useCallback((text: string) => setDraft((before) => ({ id: (before?.id ?? 0) + 1, text })), []);

  return (
    <main className="home">
      <header className="home__bar">
        <span className="wordmark">agara</span>
        <Link to="/settings" className="home__link">
          {words.settings}
        </Link>
      </header>

      {home && (
        <PeopleWheel
          name={name}
          friends={home.friends}
          onSchedule={(friend) => say(words.scheduleLine(friend.name))}
          onRemind={(friend) => say(words.reminderLine(friend.name))}
        />
      )}
      {hasFailed && (
        <div className="home__problem" role="alert">
          <p className="note note--problem">{words.failed}</p>
          <button
            type="button"
            className="button button--quiet button--inline"
            onClick={() => void reload()}
          >
            {words.tryAgain}
          </button>
        </div>
      )}

      {/* The chat never waits for what is around it. */}
      <section className="desk">
        <div className="desk__cell">{home && <UpNext call={home.call} />}</div>
        <div className="desk__cell">
          {home && (
            <Notebook
              agentName={agentName}
              reminders={home.reminders}
              suggestions={home.suggestions}
              notes={home.notes}
              onChanged={reload}
            />
          )}
        </div>
        <div className="desk__chat">
          <ChatScreen
            title={agentName}
            draft={draft}
            onNews={reload}
            corner={
              <button
                type="button"
                className="button button--main button--inline"
                onClick={() => say(words.reminderBlank)}
              >
                + {words.newReminder}
              </button>
            }
          />
        </div>
      </section>

      {home && home.recommendations.length > 0 && (
        <Coverflow
          items={home.recommendations}
          onSchedule={(from) => say(words.scheduleLine(from))}
        />
      )}
      {home && home.memories.length > 0 && <Archive files={home.memories} />}
    </main>
  );
}
