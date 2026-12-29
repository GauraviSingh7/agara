import { useWords } from "../../voice/words";

const en = {
  bell: "Notifications",
  bellNew: (count: number) => `Notifications, ${count} new`,
  empty: "Nothing new yet.",
  justNow: "just now",
  linked: (name: string) => `${name} accepted your invite. You're connected 💙`,
  board: (name: string, title: string) => `${name} added “${title}” to their board ✨`,
};

const hi: typeof en = {
  bell: "सूचनाएँ",
  bellNew: (count) => `सूचनाएँ, ${count} नई`,
  empty: "अभी कुछ नया नहीं।",
  justNow: "अभी",
  linked: (name) => `${name} ने आपका न्योता मान लिया। अब आप जुड़ गए हैं 💙`,
  board: (name, title) => `${name} ने अपने बोर्ड पर “${title}” जोड़ा ✨`,
};

export const useAlertWords = () => (useWords().locale.startsWith("hi") ? hi : en);
