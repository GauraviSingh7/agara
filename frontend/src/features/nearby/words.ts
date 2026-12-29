import { useOwnWords } from "../../voice/words/app";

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

const bn: typeof en = {
  open: "কোথাও যাওয়ার মুড আছে?",
  intro: (name) =>
    `যখন কোথাও যাওয়ার মুড থাকবে, চাপুন। ${name}-ও চাপলে আর আপনারা কাছাকাছি থাকলে, দুজনেই খবর পাবেন। ${name}-কেও আপনার জন্য এটা চালু করতে হবে।`,
  beforeTitle: "চালু করার আগে",
  sameArea: "মিল হলে বোঝা যায় আপনারা শহরের একই দিকে আছেন, সাধারণত প্রায় ৫ কিমির মধ্যে।",
  timing: (name) =>
    `মেসেজ কখন আসে, তা থেকে বোঝা যায় অন্যজন কখন চেপেছেন। আপনি আগে চাপলে জানবেন যে ${name} ঠিক তখনই চাপলেন। আপনি পরে চাপলে জানবেন যে ${name} আগেই চেপেছিলেন আর বলেছিলেন তখনও থাকবেন। উল্টো দিক থেকেও একই কথা।`,
  adult: "আমার বয়স ১৮ বা তার বেশি",
  switchOn: "চালু করুন",
  switchOff: "বন্ধ করুন",
  limits: (name) => `${name}-এর সঙ্গে দিনে একবার, আর যে কোনো সাত দিনে দুবার চাপা যায়।`,
  chooseArea: "একটা এলাকা বেছে নিন",
  area: "এলাকা",
  pickArea: "একটা বেছে নিন",
  until: "পর্যন্ত",
  midnight: "মাঝরাত",
  upHere: "আমি এখানে যেতে রাজি",
  orPosition: "অথবা ফোনের অবস্থান ব্যবহার করুন",
  positionNote:
    "শুধু প্রায় ৫ বর্গকিমির একটা মোটামুটি চৌকো জায়গা ফোন থেকে যায়, আপনার ঠিক অবস্থান কখনও নয়। এটা ২ ঘণ্টা থাকে।",
  usePosition: "আমার অবস্থান ব্যবহার করুন",
  finding: "আপনার এলাকা খোঁজা হচ্ছে…",
  noPosition: "আপনার অবস্থান পাওয়া গেল না। কোনো ব্যাপার না: বরং একটা এলাকা বেছে নিন।",
  pressed: (time) => `${time} পর্যন্ত আপনার কোথাও যাওয়ার মুড আছে।`,
  stop: "থামান",
  matched: "আপনাদের দুজনেরই কোথাও যাওয়ার মুড আছে।",
  notMatched: "এখনও কিছু ঠিক হয়নি। মিললে কিছু প্রস্তাব করব।",
  again: (day) => `${day} আবার চাপতে পারবেন।`,
  card: (name) => `আপনার আর ${name}-এর দুজনেরই কোথাও যাওয়ার মুড আছে।`,
  plan: "কিছু ঠিক করুন",
  planLine: (name) => `আমি ${name}-এর সঙ্গে দেখা করতে চাই`,
};

const mr: typeof en = {
  open: "भेटायचा मूड आहे?",
  intro: (name) =>
    `भेटायचा मूड असेल तेव्हा बटण दाबा. ${name} यांनीही बटण दाबलं आणि तुम्ही जवळपास असाल, तर दोघांना कळवलं जातं. त्यासाठी ${name} यांनीही तुमच्यासाठी हे सुरू करायला हवं.`,
  beforeTitle: "सुरू करण्यापूर्वी",
  sameArea: "जुळणी झाली म्हणजे तुम्ही दोघे शहराच्या एकाच भागात आहात, साधारणपणे 5 किलोमीटरच्या आत.",
  timing: (name) =>
    `संदेश कधी येतो यावरून समोरच्याने बटण कधी दाबलं ते कळतं. तुम्ही आधी दाबलं, तर कळेल की ${name} यांनी त्याच वेळी दाबलं. तुम्ही नंतर दाबलं, तर कळेल की ${name} यांनी आधीच दाबलं होतं आणि तोपर्यंत तिथेच असल्याचं सांगितलं होतं. हेच ${name} यांनाही लागू होतं.`,
  adult: "माझं वय 18 वर्षे किंवा त्याहून जास्त आहे",
  switchOn: "सुरू करा",
  switchOff: "बंद करा",
  limits: (name) => `${name} यांच्यासोबत: दिवसातून एकदा, आणि कोणत्याही सात दिवसांत दोनदा.`,
  chooseArea: "परिसर निवडा",
  area: "परिसर",
  pickArea: "एक निवडा",
  until: "कधीपर्यंत",
  midnight: "मध्यरात्र",
  upHere: "इथेच भेटायचा मूड आहे",
  orPosition: "किंवा फोनच्या लोकेशनवरून",
  positionNote:
    "फोनमधून फक्त साधारण 5 चौरस किलोमीटरचा ढोबळ परिसर जातो, तुमचं नेमकं ठिकाण कधीच नाही. तो 2 तास राहतो.",
  usePosition: "माझं लोकेशन वापरा",
  finding: "तुमचा परिसर शोधत आहोत…",
  noPosition: "तुमचं लोकेशन मिळालं नाही. हरकत नाही, परिसर निवडा.",
  pressed: (time) => `${time} पर्यंत तुमचा भेटायचा मूड नोंदवला आहे.`,
  stop: "थांबवा",
  matched: "तुम्हा दोघांचाही भेटायचा मूड आहे.",
  notMatched: "अजून काही प्लॅन नाही. जुळलं तर काहीतरी सुचवलं जाईल.",
  again: (day) => `पुढच्या वेळी ${day} रोजी बटण दाबता येईल.`,
  card: (name) => `तुमचा आणि ${name} यांचा, दोघांचाही भेटायचा मूड आहे.`,
  plan: "काहीतरी ठरवा",
  planLine: (name) => `${name} यांना भेटायचं आहे`,
};

const pa: typeof en = {
  open: "ਮਿਲਣ ਦਾ ਮਨ ਹੈ?",
  intro: (name) =>
    `ਜਦੋਂ ਮਿਲਣ ਦਾ ਮਨ ਹੋਵੇ, ਬਟਨ ਦਬਾਓ। ${name} ਵੱਲੋਂ ਵੀ ਬਟਨ ਦੱਬਿਆ ਜਾਵੇ ਅਤੇ ਤੁਸੀਂ ਨੇੜੇ-ਤੇੜੇ ਹੋਵੋ, ਤਾਂ ਦੋਵਾਂ ਨੂੰ ਦੱਸਿਆ ਜਾਂਦਾ ਹੈ। ਇਸ ਲਈ ${name} ਨੂੰ ਵੀ ਤੁਹਾਡੇ ਲਈ ਇਹ ਚਾਲੂ ਕਰਨਾ ਪਵੇਗਾ।`,
  beforeTitle: "ਚਾਲੂ ਕਰਨ ਤੋਂ ਪਹਿਲਾਂ",
  sameArea: "ਮੇਲ ਹੋਣ ਦਾ ਮਤਲਬ ਹੈ ਕਿ ਤੁਸੀਂ ਦੋਵੇਂ ਸ਼ਹਿਰ ਦੇ ਇੱਕੋ ਹਿੱਸੇ ਵਿੱਚ ਹੋ, ਆਮ ਤੌਰ 'ਤੇ ਲਗਭਗ 5 ਕਿਲੋਮੀਟਰ ਦੇ ਅੰਦਰ।",
  timing: (name) =>
    `ਸੁਨੇਹਾ ਕਦੋਂ ਆਉਂਦਾ ਹੈ, ਇਸ ਤੋਂ ਪਤਾ ਲੱਗਦਾ ਹੈ ਕਿ ਦੂਜੇ ਪਾਸੇ ਬਟਨ ਕਦੋਂ ਦੱਬਿਆ ਗਿਆ। ਤੁਸੀਂ ਪਹਿਲਾਂ ਦਬਾਇਆ, ਤਾਂ ਪਤਾ ਲੱਗੇਗਾ ਕਿ ${name} ਨੇ ਉਸੇ ਵੇਲੇ ਦਬਾਇਆ। ਤੁਸੀਂ ਬਾਅਦ ਵਿੱਚ ਦਬਾਇਆ, ਤਾਂ ਪਤਾ ਲੱਗੇਗਾ ਕਿ ${name} ਨੇ ਪਹਿਲਾਂ ਦਬਾਇਆ ਸੀ ਅਤੇ ਉਦੋਂ ਤੱਕ ਉੱਥੇ ਹੀ ਰਹਿਣ ਦੀ ਗੱਲ ਕਹੀ ਸੀ। ਇਹੀ ਗੱਲ ${name} 'ਤੇ ਵੀ ਲਾਗੂ ਹੁੰਦੀ ਹੈ।`,
  adult: "ਮੇਰੀ ਉਮਰ 18 ਸਾਲ ਜਾਂ ਇਸ ਤੋਂ ਵੱਧ ਹੈ",
  switchOn: "ਚਾਲੂ ਕਰੋ",
  switchOff: "ਬੰਦ ਕਰੋ",
  limits: (name) => `${name} ਨਾਲ: ਦਿਨ ਵਿੱਚ ਇੱਕ ਵਾਰ, ਅਤੇ ਕਿਸੇ ਵੀ ਸੱਤ ਦਿਨਾਂ ਵਿੱਚ ਦੋ ਵਾਰ।`,
  chooseArea: "ਇਲਾਕਾ ਚੁਣੋ",
  area: "ਇਲਾਕਾ",
  pickArea: "ਇੱਕ ਚੁਣੋ",
  until: "ਕਦੋਂ ਤੱਕ",
  midnight: "ਅੱਧੀ ਰਾਤ",
  upHere: "ਇੱਥੇ ਹੀ ਮਿਲਣ ਦਾ ਮਨ ਹੈ",
  orPosition: "ਜਾਂ ਫ਼ੋਨ ਦੀ ਲੋਕੇਸ਼ਨ ਤੋਂ",
  positionNote:
    "ਫ਼ੋਨ ਤੋਂ ਸਿਰਫ਼ ਲਗਭਗ 5 ਵਰਗ ਕਿਲੋਮੀਟਰ ਦਾ ਮੋਟਾ-ਮੋਟਾ ਇਲਾਕਾ ਜਾਂਦਾ ਹੈ, ਤੁਹਾਡੀ ਸਹੀ ਥਾਂ ਕਦੇ ਨਹੀਂ। ਇਹ 2 ਘੰਟੇ ਤੱਕ ਰਹਿੰਦਾ ਹੈ।",
  usePosition: "ਮੇਰੀ ਲੋਕੇਸ਼ਨ ਲਵੋ",
  finding: "ਤੁਹਾਡਾ ਇਲਾਕਾ ਲੱਭ ਰਹੇ ਹਾਂ…",
  noPosition: "ਤੁਹਾਡੀ ਲੋਕੇਸ਼ਨ ਨਹੀਂ ਮਿਲ ਸਕੀ। ਕੋਈ ਗੱਲ ਨਹੀਂ, ਇਲਾਕਾ ਚੁਣ ਲਵੋ।",
  pressed: (time) => `${time} ਤੱਕ ਤੁਹਾਡਾ ਮਿਲਣ ਦਾ ਮਨ ਦਰਜ ਹੈ।`,
  stop: "ਰੋਕੋ",
  matched: "ਤੁਹਾਡਾ ਦੋਵਾਂ ਦਾ ਮਿਲਣ ਦਾ ਮਨ ਹੈ।",
  notMatched: "ਹਾਲੇ ਕੋਈ ਪਲਾਨ ਨਹੀਂ। ਗੱਲ ਬਣੀ ਤਾਂ ਕੁਝ ਸੁਝਾਇਆ ਜਾਵੇਗਾ।",
  again: (day) => `ਅਗਲੀ ਵਾਰ ${day} ਨੂੰ ਬਟਨ ਦਬਾਇਆ ਜਾ ਸਕਦਾ ਹੈ।`,
  card: (name) => `ਤੁਹਾਡਾ ਅਤੇ ${name}, ਦੋਵਾਂ ਦਾ ਮਿਲਣ ਦਾ ਮਨ ਹੈ।`,
  plan: "ਕੁਝ ਤੈਅ ਕਰੋ",
  planLine: (name) => `${name} ਨੂੰ ਮਿਲਣਾ ਹੈ`,
};

export type NearbyWords = typeof en;

export const useNearbyWords = () => useOwnWords("nearby", { en, hi, bn, mr, pa });
