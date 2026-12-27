import { useState } from "react";
import { HttpError } from "../../voice/http";
import { TimeButtons } from "../../voice/TimeButtons";
import { whenOf } from "../../voice/when";
import { useSpeech } from "../../voice/useSpeech";
import { useWords } from "../../voice/words";
import type { PlaceOut } from "../chat/api";
import { answerTime, type GuestMoment } from "./api";

interface PickTimeProps {
  token: string;
  from: string;
  initial: GuestMoment;
}

/** "When can we talk?" or "When can we meet?", answered with one tap. */
export function PickTime({ token, from, initial }: PickTimeProps) {
  const words = useWords();
  const [moment, setMoment] = useState(initial);
  const [isBusy, setIsBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  const speech = useSpeech(words.locale);

  async function answer(start: string | null) {
    setIsBusy(true);
    setProblem(null);
    try {
      setMoment(await answerTime(token, start));
    } catch (error) {
      // The backend's sentences are in English, so they are only for those who read it.
      const isShown = error instanceof HttpError && words.locale === "en-IN";
      setProblem((isShown && error.message) || words.guest.failed);
    } finally {
      setIsBusy(false);
    }
  }

  // A meeting is never spoken of as a call, and says where.
  const isMeeting = moment.way === "in_person";
  const place = isMeeting && <MeetingPlace place={moment.place} from={from} />;
  const heading = isMeeting ? words.times.wantsToMeet(from) : words.times.question(from, moment.minutes);

  if (moment.chosen_start) {
    return (
      <section className="stack agreed" role="status">
        <h2 className="title">
          {isMeeting ? words.times.willMeet(from) : words.times.agreed(from)}
        </h2>
        <p className="agreed__time">{whenOf(moment.chosen_start, words.locale)}</p>
        {place}
        {isMeeting ? null : moment.join_url ? (
          <a className="button button--main" href={moment.join_url}>
            {words.times.join}
          </a>
        ) : (
          <p className="note">{words.times.keepPhoneNear}</p>
        )}
      </section>
    );
  }
  if (moment.options.length === 0) {
    return (
      <section className="stack" role="status">
        <h2 className="title">{moment.none_suited ? words.times.noneTitle : words.times.over}</h2>
        <p className="note">{words.times.sayWhen(from)}</p>
      </section>
    );
  }
  return (
    <section className="stack">
      <h2 className="title">{heading}</h2>
      {place}
      {/* What to do, and, for anyone who would rather hear it, the question and times read aloud. */}
      <div className="ask">
        <p className="lede">{words.times.tapOne}</p>
        {speech.canSpeak && (
          <button
            type="button"
            className="button button--quiet button--inline listen"
            onClick={() =>
              speech.isSpeaking
                ? speech.stop()
                : speech.speak(
                    [
                      heading,
                      ...moment.options.map((start) => whenOf(start, words.locale)),
                      words.times.tapOne,
                    ].join(". "),
                  )
            }
          >
            <SpeakerIcon />
            {speech.isSpeaking ? words.times.stopListening : words.times.listen}
          </button>
        )}
      </div>
      <TimeButtons options={moment.options} isBusy={isBusy} onAnswer={(start) => void answer(start)} />
      {problem && (
        <p className="note note--problem" role="alert">
          {problem}
        </p>
      )}
    </section>
  );
}

/** Where they would meet, with a map where there is one. Her own words for it, not the app's. */
function MeetingPlace({ place, from }: { place: PlaceOut | null; from: string }) {
  const words = useWords().times;
  const text = () => {
    if (place?.kind === "my_home") return words.yourHome;
    if (place?.kind === "their_home") return words.theirHome(from);
    if (!place?.words) return words.noPlace;
    // "near the station" already says where, so it does not take an "At" before it.
    if (place.kind === "near") return place.words.charAt(0).toUpperCase() + place.words.slice(1);
    return words.at(place.words);
  };
  return (
    <p className="meeting-place">
      {text()}
      {place?.map_url && (
        <a className="meeting-place__map" href={place.map_url} target="_blank" rel="noreferrer">
          {words.map}
        </a>
      )}
    </p>
  );
}

const SpeakerIcon = () => (
  <svg className="listen__icon" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
    <path d="M3 9.5v5h4l5 4v-13l-5 4H3Z" />
    <path d="M15.5 8.5a5 5 0 0 1 0 7M18 6a8.5 8.5 0 0 1 0 12" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
  </svg>
);
