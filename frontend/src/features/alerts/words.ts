import { useOwnWords } from "../../voice/words/app";

const en = {
  bell: "Notifications",
  bellNew: (count: number) => `Notifications, ${count} new`,
  empty: "Nothing new yet.",
  justNow: "just now",
  reply: (name: string) => `${name} replied to your note.`,
  agreed: (name: string) => `${name} said yes to your plan.`,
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
  agreed: (name) => `${name} ने आपके प्लान के लिए हाँ कर दी।`,
  moved: (name) => `${name} ने आपका प्लान बदला।`,
  cancelled: (name) => `${name} ने आपका प्लान रद्द किया।`,
  talked: (name) => `क्या आपकी ${name} से बात हुई?`,
  weekly: (name) => `${name} के साथ आपकी साप्ताहिक कॉल का समय आ गया है।`,
  linked: (name) => `${name} ने आपका न्योता मान लिया। अब आप जुड़ गए हैं 💙`,
  board: (name, title) => `${name} ने अपने बोर्ड पर “${title}” जोड़ा ✨`,
};

const bn: typeof en = {
  bell: "বিজ্ঞপ্তি",
  bellNew: (count) => `বিজ্ঞপ্তি, ${count}টি নতুন`,
  empty: "এখনও নতুন কিছু নেই।",
  justNow: "এইমাত্র",
  reply: (name) => `${name} আপনার মেসেজের উত্তর দিয়েছেন।`,
  agreed: (name) => `${name} আপনার পরিকল্পনায় হ্যাঁ বলেছেন।`,
  moved: (name) => `${name} আপনার পরিকল্পনা বদলেছেন।`,
  cancelled: (name) => `${name} আপনার পরিকল্পনা বাতিল করেছেন।`,
  talked: (name) => `${name}-এর সঙ্গে কি কথা হল?`,
  weekly: (name) => `${name}-এর সঙ্গে আপনার প্রতি সপ্তাহের কল এসে গেছে।`,
  linked: (name) => `${name} আপনার আমন্ত্রণ গ্রহণ করেছেন। এখন আপনারা যুক্ত 💙`,
  board: (name, title) => `${name} নিজের বোর্ডে “${title}” যোগ করেছেন ✨`,
};

const mr: typeof en = {
  bell: "सूचना",
  bellNew: (count) => `सूचना, ${count} नवीन`,
  empty: "अजून नवीन काही नाही.",
  justNow: "आत्ताच",
  reply: (name) => `${name} यांनी तुमच्या संदेशाला उत्तर दिलं.`,
  agreed: (name) => `${name} यांनी तुमच्या प्लॅनला हो म्हटलं.`,
  moved: (name) => `${name} यांनी तुमचा प्लॅन बदलला.`,
  cancelled: (name) => `${name} यांनी तुमचा प्लॅन रद्द केला.`,
  talked: (name) => `तुमचं ${name} यांच्याशी बोलणं झालं का?`,
  weekly: (name) => `${name} यांच्यासोबतचा तुमचा दर आठवड्याचा कॉल जवळ आला आहे.`,
  linked: (name) => `${name} यांनी तुमचं आमंत्रण स्वीकारलं. आता तुम्ही जोडलेले आहात 💙`,
  board: (name, title) => `${name} यांनी त्यांच्या बोर्डवर “${title}” जोडलं ✨`,
};

const pa: typeof en = {
  bell: "ਸੂਚਨਾਵਾਂ",
  bellNew: (count) => `ਸੂਚਨਾਵਾਂ, ${count} ਨਵੀਆਂ`,
  empty: "ਹਾਲੇ ਕੁਝ ਨਵਾਂ ਨਹੀਂ।",
  justNow: "ਹੁਣੇ",
  reply: (name) => `${name} ਨੇ ਤੁਹਾਡੇ ਸੁਨੇਹੇ ਦਾ ਜਵਾਬ ਦਿੱਤਾ।`,
  agreed: (name) => `${name} ਨੇ ਤੁਹਾਡੇ ਪਲਾਨ ਲਈ ਹਾਂ ਕਰ ਦਿੱਤੀ।`,
  moved: (name) => `${name} ਨੇ ਤੁਹਾਡਾ ਪਲਾਨ ਬਦਲਿਆ।`,
  cancelled: (name) => `${name} ਨੇ ਤੁਹਾਡਾ ਪਲਾਨ ਰੱਦ ਕੀਤਾ।`,
  talked: (name) => `ਕੀ ਤੁਹਾਡੀ ${name} ਨਾਲ ਗੱਲ ਹੋਈ?`,
  weekly: (name) => `${name} ਨਾਲ ਤੁਹਾਡੀ ਹਰ ਹਫ਼ਤੇ ਵਾਲੀ ਕਾਲ ਦਾ ਸਮਾਂ ਆ ਗਿਆ ਹੈ।`,
  linked: (name) => `${name} ਨੇ ਤੁਹਾਡਾ ਸੱਦਾ ਮੰਨ ਲਿਆ। ਹੁਣ ਤੁਸੀਂ ਜੁੜ ਗਏ ਹੋ 💙`,
  board: (name, title) => `${name} ਨੇ ਆਪਣੇ ਬੋਰਡ 'ਤੇ “${title}” ਜੋੜਿਆ ✨`,
};

export type AlertWords = typeof en;

export const useAlertWords = () => useOwnWords("alerts", { en, hi, bn, mr, pa });
