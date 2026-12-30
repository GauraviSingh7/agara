import { useEffect, useState } from "react";
import { Navigate, Route, Routes, useLocation, useNavigate } from "react-router-dom";
import { useAccount, type SignedIn } from "./features/auth/useAccount";
import { SetupScreen } from "./features/auth/SetupScreen";
import { SignInScreen } from "./features/auth/SignInScreen";
import { useAuthWords } from "./features/auth/words";
import { PersonPage } from "./features/circle/PersonPage";
import { ImportContacts } from "./features/circle/ImportContacts";
import { LeaveNote } from "./features/calls/LeaveNote";
import { BoardPage } from "./features/board/BoardPage";
import { DemoBar } from "./features/demo/DemoBar";
import { demoPeople } from "./features/demo/visit";
import { ExplorePage } from "./features/home/ExplorePage";
import { Home } from "./features/home/Home";
import { MemoriesPage } from "./features/home/MemoriesPage";
import { forgetInvite, takeInvite } from "./features/linking/invite";
import { LinkPage } from "./features/linking/LinkPage";
import { BrandBar } from "./ui/BrandBar";
import { useWords, WordsProvider } from "./voice/words";
import { useAppWords } from "./voice/words/app";

/** Sign in, then set up your agent, then talk to it. */
export function App() {
  // Before the sign-in looks at the address, as the invite is in it.
  const [invite, setInvite] = useState(takeInvite);
  const account = useAccount();
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const isSetUp = account.step === "signedIn" && account.me.account !== null;

  // A new screen or page starts at its top. Otherwise the landing's scroll carries over, and signing
  // in from the bottom of it opens the setup halfway down, and finishing the setup opens home the same
  // way. It jumps rather than glides, because the
  // page it leaves is already gone.
  useEffect(() => {
    window.scrollTo({ top: 0, behavior: "instant" });
  }, [pathname, account.step, isSetUp]);

  const words = useAppWords(
    account.step === "signedIn" && account.me.account
      ? account.me.account.language
      : navigator.language,
  );
  // A moment, and only for a language that has to be fetched first. Not in English until then.
  if (!words) return null;
  document.documentElement.lang = words.locale;
  return (
    <WordsProvider value={words}>
      {account.step === "opening" && <Opening />}
      {account.step === "offline" && <Offline onRetry={account.retry} />}
      {account.step === "signedOut" && (
        <SignInScreen
          isDemo={account.isDemo}
          isVisit={account.isVisit}
          hasVisitorDemo={account.hasVisitorDemo}
          hasFailed={account.hasFailed}
          isInvited={invite !== null}
          onSignIn={account.signIn}
          onReturn={
            account.comeBack &&
            (async () => {
              // Home, and not the settings they signed out from.
              navigate("/", { replace: true });
              await account.comeBack?.();
            })
          }
        />
      )}
      {account.step === "signedIn" && account.be && (
        <DemoBar
          people={demoPeople()}
          current={account.me.user_id}
          onBe={account.be}
          onExit={account.signOut}
        />
      )}
      {/* The key drops everything on screen when someone else signs in. */}
      {account.step === "signedIn" && (
        <Inside
          key={account.me.user_id}
          account={account}
          invite={invite}
          onInviteClosed={() => {
            forgetInvite();
            setInvite(null);
          }}
        />
      )}
    </WordsProvider>
  );
}

interface InsideProps {
  account: SignedIn;
  /** An invite to link with someone, that waits for an answer. */
  invite: string | null;
  onInviteClosed: () => void;
}

function Inside({ account, invite, onInviteClosed }: InsideProps) {
  const navigate = useNavigate();
  const { me } = account;
  if (!me.account) return <SetupScreen me={me} onSave={account.save} onSignOut={account.signOut} />;
  if (invite) {
    return (
      <LinkPage
        token={invite}
        onClose={() => {
          navigate("/", { replace: true });
          onInviteClosed();
        }}
      />
    );
  }
  return (
    <Routes>
      <Route
        path="/"
        element={<Home name={me.account.name} agentName={me.account.agent_name} />}
      />
      <Route path="/people/new" element={<PersonPage />} />
      <Route path="/people/import" element={<ImportContacts />} />
      <Route path="/people/:id" element={<PersonPage />} />
      <Route path="/explore" element={<ExplorePage />} />
      <Route path="/board" element={<BoardPage />} />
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
            onStepAway={account.stepAway}
            isDemoVisit={account.be !== undefined}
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
    <>
      <BrandBar />
      <main className="screen screen--center">
        <p className="note" role="status">
          {useAuthWords().opening}
        </p>
      </main>
    </>
  );
}

function Offline({ onRetry }: { onRetry: () => void }) {
  const words = useWords().guest;
  return (
    <>
      <BrandBar />
      <main className="screen screen--center" role="alert">
        <h1 className="title">{words.offlineTitle}</h1>
        <p className="note">{words.offlineBody}</p>
        <button type="button" className="button button--main" onClick={onRetry}>
          {words.tryAgain}
        </button>
      </main>
    </>
  );
}
