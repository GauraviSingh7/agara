import { useWords } from "../../voice/words";

const en = {
  title: "Link your accounts",
  linkWith: (name: string) => `Link with ${name}`,
  why: (name: string) =>
    `Does ${name} use Agara too? Once you are linked, what you ask goes to their own chat, and your two agents find the time.`,
  invite: (name: string) => `Invite ${name}`,
  inviteReady: (name: string) => `Send this to ${name}, and to nobody else. It works once, for 7 days.`,
  whatsapp: "Send on WhatsApp",
  copy: "Copy the link",
  copied: "Copied",
  invited: (name: string) => `Your invite is waiting for ${name}.`,
  inviteAgain: "Make a new link",
  cancelInvite: "Cancel the invite",
  answered: (account: string) => `${account} answered your invite.`,
  isItThem: (name: string) =>
    `Is this ${name}? Say yes only if you sent the link to them. If you are not sure, ask them first.`,
  yes: "Yes, link us",
  no: "No, that's not them",
  waiting: (name: string) => `You answered ${name}'s invite. You are linked once they say yes.`,
  takeBack: "Take it back",
  linked: (name: string) => `You and ${name} are linked. What you ask goes to their own chat.`,
  linkedNote: (name: string) => `${name} answered your invite. You two are linked now.`,
  unlink: "Unlink",
  unlinkSure: (name: string) =>
    `Unlink from ${name}? Calls and questions between you two are cancelled, and neither of you sees the other’s board any more. ${name} stays in your people, and you can link again later.`,
  unlinkYes: "Yes, unlink",
  unlinkNo: "Stay linked",
  failed: "That didn't work. Please try again.",
  see: "See who it is",

  signInFirst: "Someone invited you to link with them. Sign in to see who.",
  opening: "Opening the invite…",
  tryAgain: "Try again",
  offline: "We can't open the invite right now.",
  home: "Go to home",
  asks: (account: string) => `${account} would like to link with you`,
  onlyIfKnown: (account: string) =>
    `Go on only if you know ${account} and they sent you this link themselves.`,
  means: [
    "What they ask you comes here, to your own chat.",
    "They are only offered times when you are free. They never see your calendar.",
    "You see each other’s boards: films, books, music and outings. You can keep any of yours to yourself.",
    "Nothing is agreed without your yes, unless you let your agent do it.",
    "Either of you can unlink at any time.",
  ],
  who: (account: string) => `Who is ${account} to you?`,
  someoneNew: "Someone new",
  nickname: "What do you call them?",
  nicknameNote: "Only you see it.",
  accept: "Yes, link us",
  notNow: "Not now",
  doneTitle: "You're linked",
  done: (account: string) => `You and ${account} are linked now.`,
};

const hi: typeof en = {
  title: "खाते जोड़ें",
  linkWith: (name) => `${name} से खाता जोड़ें`,
  why: (name) =>
    `क्या ${name} भी Agara पर हैं? खाते जुड़ने के बाद आपका सवाल सीधे उनकी चैट में जाएगा, और दोनों के एजेंट मिलकर समय ढूँढेंगे।`,
  invite: (name) => `${name} को न्योता दें`,
  inviteReady: (name) => `इसे सिर्फ़ ${name} को भेजिए, किसी और को नहीं। यह एक ही बार चलेगा, 7 दिन तक।`,
  whatsapp: "WhatsApp पर भेजें",
  copy: "लिंक कॉपी करें",
  copied: "कॉपी हो गया",
  invited: (name) => `आपके न्योते पर ${name} के जवाब का इंतज़ार है।`,
  inviteAgain: "नया लिंक बनाएँ",
  cancelInvite: "न्योता रद्द करें",
  answered: (account) => `आपके न्योते पर ${account} का जवाब आया है।`,
  isItThem: (name) =>
    `क्या ये ${name} ही हैं? हाँ तभी कहिए जब आपने लिंक उन्हीं को भेजा हो। पक्का न हो, तो पहले उनसे पूछ लीजिए।`,
  yes: "हाँ, जोड़ दें",
  no: "नहीं, ये वे नहीं हैं",
  waiting: (name) => `आपने ${name} के न्योते का जवाब दे दिया है। उनकी हाँ के बाद आपके खाते जुड़ जाएँगे।`,
  takeBack: "जवाब वापस लें",
  linked: (name) => `आपका और ${name} का खाता जुड़ा है। आपका सवाल सीधे उनकी चैट में जाता है।`,
  linkedNote: (name) => `${name} ने आपके न्योते का जवाब दिया। अब आपके खाते जुड़ गए हैं।`,
  unlink: "खाते अलग करें",
  unlinkSure: (name) =>
    `${name} से खाता अलग करना है? आप दोनों के बीच की कॉल और सवाल रद्द हो जाएँगे, और एक-दूसरे का बोर्ड नहीं दिखेगा। ${name} आपके लोगों में बने रहेंगे, और आप बाद में फिर जुड़ सकते हैं।`,
  unlinkYes: "हाँ, अलग करें",
  unlinkNo: "जुड़े रहें",
  failed: "यह नहीं हो पाया। फिर से कोशिश कीजिए।",
  see: "देखिए कौन हैं",

  signInFirst: "किसी ने आपको Agara पर जुड़ने का न्योता दिया है। कौन हैं, यह देखने के लिए साइन इन कीजिए।",
  opening: "न्योता खुल रहा है…",
  tryAgain: "फिर से कोशिश करें",
  offline: "न्योता अभी नहीं खुल रहा है।",
  home: "होम पर जाएँ",
  asks: (account) => `${account} की ओर से जुड़ने का न्योता`,
  onlyIfKnown: (account) =>
    `आगे तभी बढ़िए जब आप ${account} को जानते हों और यह लिंक उन्होंने ही आपको भेजा हो।`,
  means: [
    "उनके सवाल यहीं, आपकी अपनी चैट में आएँगे।",
    "उन्हें सिर्फ़ वही समय दिखेंगे जब आप खाली हों। आपका कैलेंडर उन्हें कभी नहीं दिखता।",
    "आप दोनों को एक-दूसरे का बोर्ड दिखेगा: फ़िल्में, किताबें और घूमने की जगहें। जो चाहें, उसे सिर्फ़ अपने लिए रख सकते हैं।",
    "आपकी हाँ के बिना कुछ तय नहीं होता, जब तक आप अपने एजेंट को इसकी इजाज़त न दें।",
    "दोनों में से कोई भी, कभी भी खाते अलग कर सकता है।",
  ],
  who: (account) => `${account} आपके कौन हैं?`,
  someoneNew: "कोई नए व्यक्ति",
  nickname: "आप उन्हें क्या कहकर बुलाते हैं?",
  nicknameNote: "यह सिर्फ़ आपको दिखता है।",
  accept: "हाँ, जोड़ दें",
  notNow: "अभी नहीं",
  doneTitle: "खाते जुड़ गए",
  done: (account) => `अब आप और ${account} जुड़ गए हैं।`,
};

/** English until a language has its own words, as in the voice screens. */
export const useLinkWords = () => (useWords().locale.startsWith("hi") ? hi : en);
