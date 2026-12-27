import { useEffect } from "react";
import { Navigate, Route, Routes, useLocation, useNavigate } from "react-router-dom";
import { useAccount, type SignedIn } from "./features/auth/useAccount";
import { SetupScreen } from "./features/auth/SetupScreen";
import { SignInScreen } from "./features/auth/SignInScreen";
import { useAuthWords } from "./features/auth/words";
import { PersonPage } from "./features/circle/PersonPage";
import { LeaveNote } from "./features/calls/LeaveNote";
import { ExplorePage } from "./features/home/ExplorePage";
import { Home } from "./features/home/Home";
import { MemoriesPage } from "./features/home/MemoriesPage";
import { useWords, WordsProvider, wordsFor } from "./voice/words";

/** Sign in, then set up your agent, then talk to it. */
export function App() {
  const account = useAccount();
  const { pathname } = useLocation();
  const isSetUp = account.step === "signedIn" && account.me.account !== null;

  // A new screen or page starts at its top. Otherwise the landing's scroll carries over, and signing
  // in from the bottom of it opens the setup halfway down, and finishing the setup opens home the same
  // way. It jumps rather than glides, because the
  // page it leaves is already gone.
  useEffect(() => {
    window.scrollTo({ top: 0, behavior: "instant" });
  }, [pathname, account.step, isSetUp]);

  const words = wordsFor(
    account.step === "signedIn" && account.me.account
      ? account.me.account.language
      : navigator.language,
  );
  document.documentElement.lang = words.locale;
  return (
    <WordsProvider value={words}>
      {account.step === "opening" && <Opening />}
      {account.step === "offline" && <Offline onRetry={account.retry} />}
      {account.step === "signedOut" && (
        <SignInScreen
          isDemo={account.isDemo}
          hasFailed={account.hasFailed}
          onSignIn={account.signIn}
        />
      )}
      {/* The key drops everything on screen when someone else signs in. */}
      {account.step === "signedIn" && <Inside key={account.me.user_id} account={account} />}
    </WordsProvider>
  );
}

function Inside({ account }: { account: SignedIn }) {
  const navigate = useNavigate();
  const { me } = account;
  if (!me.account) return <SetupScreen me={me} onSave={account.save} onSignOut={account.signOut} />;
  return (
    <Routes>
      <Route
        path="/"
        element={<Home name={me.account.name} agentName={me.account.agent_name} />}
      />
      <Route path="/people/new" element={<PersonPage />} />
      <Route path="/people/:id" element={<PersonPage />} />
      <Route path="/explore" element={<ExplorePage />} />
      <Route path="/memories" element={<MemoriesPage />} />
      <Route
        path="/settings"
        element={
          <SetupScreen
            me={me}
            onSave={async (setup) => {
              await account.save(setup);
              navigate("/");
            }}
            onSignOut={account.signOut}
          />
        }
      />
      {/* From "No answer" to "Did you two talk?". */}
      <Route path="/record" element={<LeaveNote myName={me.account.name} />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

function Opening() {
  return (
    <main className="screen screen--center">
      <p className="note" role="status">
        {useAuthWords().opening}
      </p>
    </main>
  );
}

function Offline({ onRetry }: { onRetry: () => void }) {
  const words = useWords().guest;
  return (
    <main className="screen screen--center" role="alert">
      <h1 className="title">{words.offlineTitle}</h1>
      <p className="note">{words.offlineBody}</p>
      <button type="button" className="button button--main" onClick={onRetry}>
        {words.tryAgain}
      </button>
    </main>
  );
}
