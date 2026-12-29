import { useEffect, useState } from "react";
import { HttpError } from "../../voice/http";
import { clockOf } from "../../voice/when";
import { useWords } from "../../voice/words";
import { myOffers, shareTime, type Friend, type Offer } from "./data";

interface PostItsProps {
  friends: Friend[];
  onAsk: (person: string) => void;
}

const CHECK_AGAIN = 60_000;

function match(offer?: Offer) {
  const end = offer?.together_until;
  return end && Date.parse(end) > Date.now() ? end : null;
}

/** Only our own offers come back. A match is visible for the shorter of the two openings. */
export function PostIts({ friends, onAsk }: PostItsProps) {
  const { locale, home: words } = useWords();
  const linked = friends.filter((friend) => friend.hasApp);
  const [offers, setOffers] = useState<Offer[]>([]);
  const [saving, setSaving] = useState(false);
  const [failed, setFailed] = useState(false);
  const [problem, setProblem] = useState("");
  const [revision, setRevision] = useState(0);
  const hasPeople = linked.length > 0;

  useEffect(() => {
    if (!hasPeople || saving) return;
    let current = true;
    let timer: number;
    const check = async () => {
      if (document.hidden) return;
      try {
        const found = await myOffers();
        if (!current) return;
        setOffers(found);
        setFailed(false);
        if (found.length) timer = window.setTimeout(check, CHECK_AGAIN);
      } catch {
        if (!current) return;
        setFailed(true);
        timer = window.setTimeout(check, CHECK_AGAIN);
      }
    };
    void check();
    const resume = () => {
      window.clearTimeout(timer);
      if (!document.hidden) setRevision((n) => n + 1);
    };
    document.addEventListener("visibilitychange", resume);
    return () => {
      current = false;
      window.clearTimeout(timer);
      document.removeEventListener("visibilitychange", resume);
    };
  }, [hasPeople, saving, revision]);

  // Expire locally even when a refresh is slow or the phone loses its connection.
  useEffect(() => {
    const ends = offers.flatMap((offer) => [offer.until, offer.together_until]);
    const now = Date.now();
    const times = ends.map((end) => Date.parse(end ?? "")).filter((time) => time > now);
    if (!times.length) return;
    const timer = window.setTimeout(() => setRevision((n) => n + 1), Math.min(...times) - now);
    return () => window.clearTimeout(timer);
  }, [offers, revision]);

  const change = async ({ id, name }: Friend, action: "share" | "stop" | "ask") => {
    setSaving(true);
    setProblem("");
    try {
      if (action === "ask") {
        // Either person can stop between checks. Only draft a call if it still suits both.
        const latest = await myOffers();
        setOffers(latest);
        if (match(latest.find((offer) => offer.person_id === id))) onAsk(name);
        else setProblem(words.noLongerFree);
      } else {
        await shareTime(id, action === "share");
        if (action === "stop") setOffers((before) => before.filter((offer) => offer.person_id !== id));
      }
    } catch (error) {
      setProblem(error instanceof HttpError && error.status === 422 ? words.notFree : words.freeFailed);
    } finally {
      setSaving(false);
      setRevision((n) => n + 1);
    }
  };

  return (
    <section className="postits" aria-labelledby="postits-title">
      <header className="postits__head">
        <h2 id="postits-title" className="title">{words.freeTimes}</h2>
        <p className="note">{hasPeople ? words.freeTimesBody : words.noFreeTimes}</p>
      </header>
      {(problem || failed) && <p role="alert" className="note">{problem || words.freeFailed}</p>}
      <ul className="postits__wall">
        {linked.map((friend) => {
          const { id, name } = friend;
          const mine = offers.find((offer) => offer.person_id === id && Date.parse(offer.until) > Date.now());
          const together = !failed && match(mine);
          return (
            <li key={id} className="postit">
              <p className="postit__name">{name}</p>
              {mine && <p className="note">{words.sharingUntil(clockOf(mine.until, locale))}</p>}
              {together && (
                <>
                  <strong role="status">{words.bothFree(clockOf(together, locale))}</strong>
                  <button
                    type="button"
                    className="button button--main"
                    disabled={saving}
                    onClick={() => void change(friend, "ask")}
                  >
                    {words.askNow(name)}
                  </button>
                </>
              )}
              <button
                type="button"
                className="button button--plain"
                disabled={saving}
                aria-label={mine ? words.stopFreeLabel(name) : undefined}
                onClick={() => void change(friend, mine ? "stop" : "share")}
              >
                {mine ? words.stopFree() : words.shareFree(name)}
              </button>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
