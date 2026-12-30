import { useCallback, useEffect, useState } from "react";

/**
 * Reading a few words aloud with the voice already on the phone, which costs nothing and sends
 * nothing anywhere. It is offered only where the phone has a voice for the language: reading Hindi
 * in an English voice would be worse than not reading it.
 */
export function useSpeech(locale: string) {
  const synth = typeof window !== "undefined" ? window.speechSynthesis : undefined;
  const language = locale.slice(0, 2).toLowerCase();
  const [hasVoice, setHasVoice] = useState(false);
  const [isSpeaking, setIsSpeaking] = useState(false);

  useEffect(() => {
    if (!synth) return;
    // Some phones fill the list of voices a moment after the page opens.
    const look = () => setHasVoice(synth.getVoices().some((voice) => voice.lang.slice(0, 2).toLowerCase() === language));
    look();
    synth.addEventListener?.("voiceschanged", look);
    return () => {
      synth.removeEventListener?.("voiceschanged", look);
      synth.cancel();
    };
  }, [synth, language]);

  const stop = useCallback(() => {
    synth?.cancel();
    setIsSpeaking(false);
  }, [synth]);

  const speak = useCallback(
    (text: string) => {
      if (!synth) return;
      synth.cancel();
      const line = new SpeechSynthesisUtterance(text);
      line.lang = locale;
      line.onend = line.onerror = () => setIsSpeaking(false);
      setIsSpeaking(true);
      synth.speak(line);
    },
    [synth, locale],
  );

  return { canSpeak: Boolean(synth) && hasVoice, isSpeaking, speak, stop };
}
