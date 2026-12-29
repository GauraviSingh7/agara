import { useWords } from "../../voice/words";

const en = {
  bell: "Notifications",
  bellNew: (count: number) => `Notifications, ${count} new`,
  empty: "Nothing new yet.",
  justNow: "just now",
  reply: (name: string) => `${name} replied to your note.`,
  moved: (name: string) => `${name} changed your plan.`,
  cancelled: (name: string) => `${name} cancelled your plan.`,
  talked: (name: string) => `Did you and ${name} talk?`,
  weekly: (name: string) => `Your weekly call with ${name} is coming up.`,
  linked: (name: string) => `${name} accepted your invite. You're connected 💙`,
  board: (name: string, title: string) => `${name} added “${title}” to their board ✨`,
};

const hi: typeof en = {
  bell: "सूचनाएँ",
  bellNew: (count) => `सूचनाएँ, ${count} नई`,
  empty: "अभी कुछ नया नहीं।",
  justNow: "अभी",
  reply: (name) => `${name} ने आपके संदेश का जवाब दिया।`,
  moved: (name) => `${name} ने आपका प्लान बदला।`,
  cancelled: (name) => `${name} ने आपका प्लान रद्द किया।`,
  talked: (name) => `क्या आपकी ${name} से बात हुई?`,
  weekly: (name) => `${name} के साथ आपकी साप्ताहिक कॉल का समय आ गया है।`,
  linked: (name) => `${name} ने आपका न्योता मान लिया। अब आप जुड़ गए हैं 💙`,
  board: (name, title) => `${name} ने अपने बोर्ड पर “${title}” जोड़ा ✨`,
};

export const useAlertWords = () => (useWords().locale.startsWith("hi") ? hi : en);
