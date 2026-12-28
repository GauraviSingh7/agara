import { useEffect, useRef, useState } from "react";
import { HttpError } from "../../voice/http";
import { confirmLink, type Invite, makeInvite, undoLink } from "./api";
import { useLinks } from "./useLinks";
import { useLinkWords } from "./words";
import "./linking.css";

/** On someone's page: invite them, say that it is them, or unlink. It sits in that page's form, so
 * it takes its group styling. */
export function LinkSection({ personId, name }: { personId: string; name: string }) {
  const words = useLinkWords();
  const { links, reload } = useLinks();
  const [invite, setInvite] = useState<Invite | null>(null);
  const [isCopied, setIsCopied] = useState(false);
  const [isAsking, setIsAsking] = useState(false);
  const [isBusy, setIsBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);

  // Home's "Link with…" leads straight here, past the form above it, once there is something to show.
  const section = useRef<HTMLElement>(null);
  const hasLoaded = links !== null;
  useEffect(() => {
    if (hasLoaded && window.location.hash === "#link") section.current?.scrollIntoView();
  }, [hasLoaded]);

  const act = async (work: () => Promise<unknown>) => {
    setIsBusy(true);
    setProblem(null);
    try {
      await work();
    } catch (error) {
      setProblem((error instanceof HttpError && error.message) || words.failed);
    }
    await reload();
    setIsBusy(false);
  };
  const makeOne = () =>
    act(async () => {
      setInvite(await makeInvite(personId));
      setIsCopied(false);
    });
  const undo = () =>
    act(async () => {
      await undoLink(personId);
      setInvite(null);
      setIsAsking(false);
    });

  if (!links) return null;
  const link = links.find((one) => one.person_id === personId);
  const button = (label: string, onClick: () => unknown, kind = "plain") => (
    <button
      type="button"
      className={`button button--${kind}`}
      disabled={isBusy}
      onClick={() => void onClick()}
    >
      {label}
    </button>
  );

  return (
    <section ref={section} className="setup__group link-section" aria-labelledby="link-title">
      <h2 id="link-title" className="setup__legend" data-step="04">
        {words.title}
      </h2>
      <div className="stack">
        {!link && (
          <>
            <p className="note">{words.why(name)}</p>
            {button(words.invite(name), makeOne, "quiet")}
          </>
        )}
        {link?.state === "invited" && (
          <>
            <p role="status">{invite ? words.inviteReady(name) : words.invited(name)}</p>
            {invite ? (
              <>
                {/* A plain link, because phones block windows that a script opens. */}
                <a
                  className="button button--main"
                  href={invite.whatsapp_url}
                  target="_blank"
                  rel="noreferrer"
                >
                  {words.whatsapp}
                </a>
                {button(
                  isCopied ? words.copied : words.copy,
                  () =>
                    navigator.clipboard.writeText(invite.url).then(
                      () => setIsCopied(true),
                      () => setProblem(words.failed),
                    ),
                  "quiet",
                )}
              </>
            ) : (
              button(words.inviteAgain, makeOne, "quiet")
            )}
            {button(words.cancelInvite, undo)}
          </>
        )}
        {link?.state === "answered" && (
          <>
            <p role="status">{words.answered(link.answered_name ?? "")}</p>
            <p className="note">{words.isItThem(name)}</p>
            {button(words.yes, () => act(() => confirmLink(personId, link.invite_id ?? "")), "main")}
            {button(words.no, undo, "quiet")}
          </>
        )}
        {link?.state === "waiting" && (
          <>
            <p role="status">{words.waiting(name)}</p>
            {button(words.takeBack, undo)}
          </>
        )}
        {link?.state === "linked" &&
          (isAsking ? (
            <div className="stack" role="group" aria-label={words.unlink}>
              <p>{words.unlinkSure(name)}</p>
              {button(words.unlinkYes, undo, "quiet")}
              {button(words.unlinkNo, () => setIsAsking(false))}
            </div>
          ) : (
            <>
              <p role="status">{words.linked(name)}</p>
              {button(words.unlink, () => setIsAsking(true))}
            </>
          ))}
        {problem && (
          <p className="note note--problem" role="alert">
            {problem}
          </p>
        )}
      </div>
    </section>
  );
}
