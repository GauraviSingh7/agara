import { useWords } from "../../voice/words";

const en = {
  open: "Up for a plan?",
  intro: (name: string) =>
    `Press when you're up for a plan. If ${name} presses too and you're close by, you both hear about it. ${name} has to switch this on for you as well.`,
  beforeTitle: "Before you switch it on",
  sameArea: "A match says you are in the same part of the city, usually within about 5 km.",
  timing: (name: string) =>
    `When the message comes shows when the other pressed. If you press first, you learn that ${name} pressed just then. If you press second, you learn that ${name} pressed earlier and said they would still be there. The same is true the other way round.`,
  adult: "I'm 18 or older",
  switchOn: "Switch it on",
  switchOff: "Switch it off",
  limits: (name: string) => `One press a day, and two in any seven days, with ${name}.`,
  chooseArea: "Choose an area",
  area: "Area",
  pickArea: "Pick one",
  until: "Until",
  midnight: "Midnight",
  upHere: "I'm up for it here",
  orPosition: "Or use your phone's position",
  positionNote:
    "Only a rough square of about 5 sq km leaves your phone, never your exact position. It lasts 2 hours.",
  usePosition: "Use my position",
  finding: "Finding your area…",
  noPosition: "I couldn't get your position. That's fine: choose an area instead.",
  pressed: (time: string) => `You're up for a plan until ${time}.`,
  stop: "Stop",
  matched: "You're both up for a plan.",
  notMatched: "No plan yet. I'll suggest something if it lines up.",
  again: (day: string) => `You can press again on ${day}.`,
  card: (name: string) => `You and ${name} are both up for a plan.`,
  plan: "Plan something",
  planLine: (name: string) => `I want to meet ${name}`,
};

const hi: typeof en = {
  open: "मिलने का मन है?",
  intro: (name) =>
    `जब मिलने का मन हो, बटन दबाइए। ${name} की तरफ़ से भी बटन दबे और आप पास-पास हों, तो दोनों को बताया जाता है। इसके लिए ${name} को भी आपके लिए इसे चालू करना होगा।`,
  beforeTitle: "चालू करने से पहले",
  sameArea: "मेल होने का मतलब है कि आप दोनों शहर के एक ही हिस्से में हैं, आमतौर पर लगभग 5 किलोमीटर के अंदर।",
  timing: (name) =>
    `संदेश कब आता है, इससे पता चलता है कि दूसरी तरफ़ बटन कब दबा। आपने पहले दबाया, तो पता चलेगा कि ${name} ने उसी वक़्त दबाया। आपने बाद में दबाया, तो पता चलेगा कि ${name} ने पहले दबाया था और तब तक वहीं रहने की बात कही थी। यही बात ${name} पर भी लागू होती है।`,
  adult: "मेरी उम्र 18 साल या उससे ज़्यादा है",
  switchOn: "चालू करें",
  switchOff: "बंद करें",
  limits: (name) => `${name} के साथ: दिन में एक बार, और किसी भी सात दिन में दो बार।`,
  chooseArea: "इलाक़ा चुनें",
  area: "इलाक़ा",
  pickArea: "एक चुनें",
  until: "कब तक",
  midnight: "आधी रात",
  upHere: "यहीं मिलने का मन है",
  orPosition: "या फ़ोन की लोकेशन से",
  positionNote:
    "फ़ोन से सिर्फ़ लगभग 5 वर्ग किलोमीटर का मोटा-मोटा इलाक़ा जाता है, आपकी सही जगह कभी नहीं। यह 2 घंटे तक रहता है।",
  usePosition: "मेरी लोकेशन लें",
  finding: "आपका इलाक़ा ढूँढ रहे हैं…",
  noPosition: "आपकी लोकेशन नहीं मिल पाई। कोई बात नहीं, इलाक़ा चुन लीजिए।",
  pressed: (time) => `${time} तक आपका मिलने का मन दर्ज है।`,
  stop: "रोकें",
  matched: "आप दोनों का मिलने का मन है।",
  notMatched: "अभी कोई प्लान नहीं। बात बनी तो कुछ सुझाया जाएगा।",
  again: (day) => `अगली बार ${day} को बटन दबाया जा सकता है।`,
  card: (name) => `आप और ${name}, दोनों का मिलने का मन है।`,
  plan: "कुछ तय करें",
  planLine: (name) => `${name} से मिलना है`,
};

export const useNearbyWords = () => (useWords().locale.startsWith("hi") ? hi : en);
