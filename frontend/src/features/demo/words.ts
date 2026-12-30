import { useWords } from "../../voice/words";

const en = {
  open: "Try the demo, no sign-in",
  openNote: "You get made-up friends, a full calendar and a board to play with.",
  label: "Demo",
  about: "Everyone here is made up. See it as:",
  again: "Start again",
  exit: "Exit demo",
  tryTitle: "What to try",
  tryNote: "Tap one to put it in the chat, then send it.",
  agrees: "Kabir's agent agrees by itself",
  asks: "Meera is asked. Switch to Meera to answer, in Hindi",
  guest: "Dadi has no app, and gets a link. Open it to be Dadi",
  reminds: "A reminder, in your own words",
  plans: "What is in your calendar",
  remembers: "Something to remember about Kabir",
  watch: "Watch a film together",
  watchNote: "On your board, Riya wants to see one too",
  explore: "See your friends' boards",
  exploreNote: "Tap “Me too” on something you'd like",
};

const hi: typeof en = {
  open: "डेमो देखिए, साइन इन के बिना",
  openNote: "इसमें काल्पनिक दोस्त, भरा हुआ कैलेंडर और बोर्ड मिलेगा।",
  label: "डेमो",
  about: "यहाँ सब काल्पनिक हैं। इनकी तरह देखिए:",
  again: "फिर से शुरू करें",
  exit: "डेमो से बाहर निकलें",
  tryTitle: "क्या आज़माएँ",
  tryNote: "किसी एक पर टैप कीजिए, वह चैट में आ जाएगा। फिर भेज दीजिए।",
  agrees: "कबीर का एजेंट ख़ुद हाँ कर देता है",
  asks: "मीरा से पूछा जाता है। जवाब देने के लिए मीरा बनिए",
  guest: "दादी के पास ऐप नहीं है, उन्हें लिंक मिलता है। उसे खोलकर दादी बनिए",
  reminds: "अपने शब्दों में एक रिमाइंडर",
  plans: "आपके कैलेंडर में क्या है",
  remembers: "कबीर के बारे में याद रखने की एक बात",
  watch: "साथ में फ़िल्म देखिए",
  watchNote: "आपके बोर्ड की एक फ़िल्म रिया भी देखना चाहती है",
  explore: "दोस्तों के बोर्ड देखिए",
  exploreNote: "जो अच्छा लगे उस पर “मैं भी” टैप कीजिए",
};

/** Only the demo has these, so the other languages show them in English. */
export const useDemoWords = () => (useWords().locale.startsWith("hi") ? hi : en);

/** What to type, as a person would, in more than one language. */
export const LINES = [
  { say: "Find a time to talk to Kabir tomorrow evening", why: "agrees" },
  { say: "Ask Meera when she is free to talk on Sunday", why: "asks" },
  { say: "Dadi se kal shaam baat karni hai", why: "guest" },
  { say: "Remind me to buy sweets for Nana tomorrow at 6 pm", why: "reminds" },
  { say: "What do I have planned tomorrow?", why: "plans" },
  { say: "Kabir prefers evenings", why: "remembers" },
] as const;
