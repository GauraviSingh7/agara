import { useCallback, useEffect, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { AppNav } from "../../ui/AppNav";
import { ScrollUp } from "../../ui/ScrollUp";
import { useWords } from "../../voice/words";
import { CalendarPanel } from "../calendar/CalendarPanel";
import { ChatScreen, type Draft } from "../chat/ChatScreen";
import { FamilyWeek } from "./FamilyWeek";
import type { Home as HomeData } from "./data";
import { LoadProblem } from "./LoadProblem";
import { Notes } from "./Notes";
import { PeopleBook } from "./PeopleBook";
import { PostIts } from "./PostIts";
import { UpNext } from "./UpNext";
import { Updates } from "./Updates";
import { useHome } from "./useHome";
import "./home.css";

interface HomeProps {
  name: string;
  agentName: string;
}

/** The calls and reminders there are now, in a line that changes when they do. */
const planned = ({ friends, call, reminders }: HomeData) =>
  JSON.stringify([
    call && [call.momentId, call.start, call.minutes],
    friends.map((friend) => friend.nextCall),
    reminders.map((reminder) => [reminder.id, reminder.at]),
  ]);

/** Where you land: who to talk to, what is coming up, your week, and your agent beside it. */
export function Home({ name, agentName }: HomeProps) {
  const words = useWords().home;
  const { home, hasFailed, reload } = useHome();
  const [draft, setDraft] = useState<Draft>();
  const location = useLocation();
  const navigate = useNavigate();

  // A new id each time, so asking for the same line twice still fills the box twice.
  const say = useCallback(
    (text: string) => setDraft((before) => ({ id: (before?.id ?? 0) + 1, text })),
    [],
  );

  // Other pages send you here with something to ask, such as a call about a book. Take it once.
  useEffect(() => {
    const sent = (location.state as { draft?: string } | null)?.draft;
    if (!sent) return;
    say(sent);
    navigate(location.pathname, { replace: true, state: null });
  }, [location.state, location.pathname, navigate, say]);

  return (
    <>
      <AppNav />
      <main className="home">
        {home && (
          <PeopleBook
            name={name}
            friends={home.friends}
            onSchedule={(friend) => say(words.scheduleLine(friend.name))}
            onRemind={(friend) => say(words.reminderLine(friend.name))}
          />
        )}
        {home && <FamilyWeek friends={home.friends} reminders={home.reminders} />}
        {hasFailed && <LoadProblem onRetry={() => void reload()} />}

        {/* The chat never waits for what is around it. */}
        <section className="desk" aria-label={agentName}>
          <div className="desk__cell">{home && <UpNext call={home.call} onChanged={reload} />}</div>
          <div className="desk__cell">
            {home && (
              <Updates
                updates={home.updates}
                reminders={home.reminders}
                onCall={(person) => say(words.scheduleLine(person))}
                onChanged={reload}
              />
            )}
          </div>
          <div className="desk__chat">
            <ChatScreen
              title={agentName}
              draft={draft}
              people={home?.friends.map((friend) => friend.name) ?? []}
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

        <CalendarPanel planned={home ? planned(home) : undefined} />
        {home && (
          <>
            <PostIts friends={home.friends} onAsk={(person) => say(words.callNow(person))} />
            <Notes notes={home.notes} people={home.friends} onChanged={reload} />
          </>
        )}
      </main>
      <ScrollUp label={words.toTop} />
    </>
  );
}
