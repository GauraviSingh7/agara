import { Component, type ErrorInfo, type ReactNode } from "react";

/** In the language of the page when it is one of these, and in English otherwise. It cannot use the app's words: those may be what broke. */
const SAYS: Record<string, { title: string; body: string; reload: string }> = {
  en: { title: "Something went wrong", body: "Nothing you did has been lost. Reloading the page usually puts it right.", reload: "Reload" },
  hi: { title: "कुछ गड़बड़ हो गई", body: "आपका किया हुआ कुछ भी खोया नहीं है। पेज को दोबारा खोलने से अक्सर सब ठीक हो जाता है।", reload: "दोबारा खोलें" },
  bn: { title: "কিছু একটা গোলমাল হয়েছে", body: "আপনার করা কিছুই হারায়নি। পাতাটা আবার খুললে সাধারণত সব ঠিক হয়ে যায়।", reload: "আবার খুলুন" },
  gu: { title: "કંઈક ગરબડ થઈ", body: "તમે કરેલું કંઈ પણ ખોવાયું નથી. પેજ ફરીથી ખોલવાથી મોટે ભાગે બધું બરાબર થઈ જાય છે.", reload: "ફરીથી ખોલો" },
  kn: { title: "ಏನೋ ತಪ್ಪಾಗಿದೆ", body: "ನೀವು ಮಾಡಿದ ಯಾವುದೂ ಕಳೆದುಹೋಗಿಲ್ಲ. ಪುಟವನ್ನು ಮತ್ತೆ ತೆರೆದರೆ ಸಾಮಾನ್ಯವಾಗಿ ಸರಿಯಾಗುತ್ತದೆ.", reload: "ಮತ್ತೆ ತೆರೆಯಿರಿ" },
  ml: { title: "എന്തോ പിശക് പറ്റി", body: "നിങ്ങൾ ചെയ്തതൊന്നും നഷ്ടപ്പെട്ടിട്ടില്ല. പേജ് വീണ്ടും തുറന്നാൽ സാധാരണ ശരിയാകും.", reload: "വീണ്ടും തുറക്കൂ" },
  or: { title: "କିଛି ଭୁଲ୍ ହୋଇଗଲା", body: "ଆପଣ କରିଥିବା କିଛି ବି ହଜିନାହିଁ। ପୃଷ୍ଠାଟି ପୁଣି ଖୋଲିଲେ ସାଧାରଣତଃ ଠିକ୍ ହୋଇଯାଏ।", reload: "ପୁଣି ଖୋଲନ୍ତୁ" },
  ta: { title: "ஏதோ தவறாகிவிட்டது", body: "நீங்கள் செய்த எதுவும் தொலையவில்லை. பக்கத்தை மீண்டும் திறந்தால் பெரும்பாலும் சரியாகிவிடும்.", reload: "மீண்டும் திறங்கள்" },
  te: { title: "ఏదో పొరపాటు జరిగింది", body: "మీరు చేసినది ఏదీ పోలేదు. పేజీని మళ్లీ తెరిస్తే సాధారణంగా సరిపోతుంది.", reload: "మళ్లీ తెరవండి" },
  mr: { title: "काहीतरी चुकलं", body: "तुम्ही केलेलं काहीही हरवलेलं नाही. पान पुन्हा उघडल्यावर बहुतेक वेळा सगळं ठीक होतं.", reload: "पुन्हा उघडा" },
  pa: { title: "ਕੁਝ ਗੜਬੜ ਹੋ ਗਈ", body: "ਤੁਹਾਡਾ ਕੀਤਾ ਹੋਇਆ ਕੁਝ ਵੀ ਗੁਆਚਿਆ ਨਹੀਂ। ਪੰਨਾ ਦੁਬਾਰਾ ਖੋਲ੍ਹਣ ਨਾਲ ਅਕਸਰ ਸਭ ਠੀਕ ਹੋ ਜਾਂਦਾ ਹੈ।", reload: "ਦੁਬਾਰਾ ਖੋਲ੍ਹੋ" },
};

interface State {
  hasFailed: boolean;
}

/**
 * Round the whole page. If anything in it fails while it is drawn, a page that says so and offers to try
 * again is shown, and not a blank one, which says nothing and gives nothing to press.
 */
export class ErrorBoundary extends Component<{ children: ReactNode }, State> {
  state: State = { hasFailed: false };

  static getDerivedStateFromError(): State {
    return { hasFailed: true };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    // Kept in the browser's console, for whoever looks into it. Nothing is sent anywhere.
    console.error("The page failed to draw:", error, info.componentStack);
  }

  render() {
    if (!this.state.hasFailed) return this.props.children;
    const says = SAYS[document.documentElement.lang.slice(0, 2)] ?? SAYS.en!;
    return (
      <main className="screen screen--center" role="alert">
        <h1 className="title">{says.title}</h1>
        <p className="lede">{says.body}</p>
        <button type="button" className="button button--main" onClick={() => window.location.reload()}>
          {says.reload}
        </button>
      </main>
    );
  }
}
