import { useOwnWords } from "../../voice/words/app";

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

const mr: typeof en = {
  bell: "सूचना",
  bellNew: (count) => `सूचना, ${count} नवीन`,
  empty: "अजून नवीन काही नाही.",
  justNow: "आत्ताच",
  linked: (name) => `${name} यांनी तुमचं आमंत्रण स्वीकारलं. आता तुम्ही जोडलेले आहात 💙`,
  board: (name, title) => `${name} यांनी त्यांच्या बोर्डवर “${title}” जोडलं ✨`,
};

const pa: typeof en = {
  bell: "ਸੂਚਨਾਵਾਂ",
  bellNew: (count) => `ਸੂਚਨਾਵਾਂ, ${count} ਨਵੀਆਂ`,
  empty: "ਹਾਲੇ ਕੁਝ ਨਵਾਂ ਨਹੀਂ।",
  justNow: "ਹੁਣੇ",
  linked: (name) => `${name} ਨੇ ਤੁਹਾਡਾ ਸੱਦਾ ਮੰਨ ਲਿਆ। ਹੁਣ ਤੁਸੀਂ ਜੁੜ ਗਏ ਹੋ 💙`,
  board: (name, title) => `${name} ਨੇ ਆਪਣੇ ਬੋਰਡ 'ਤੇ “${title}” ਜੋੜਿਆ ✨`,
};

export const useAlertWords = () => useOwnWords({ en, hi, mr, pa });
