import { Component, type ErrorInfo, type ReactNode } from "react";

/** In the language of the page when it is one of these, and in English otherwise. It cannot use the app's words: those may be what broke. */
const SAYS = {
  en: { title: "Something went wrong", body: "Nothing you did has been lost. Reloading the page usually puts it right.", reload: "Reload" },
  hi: { title: "कुछ गड़बड़ हो गई", body: "आपका किया हुआ कुछ भी खोया नहीं है। पेज को दोबारा खोलने से अक्सर सब ठीक हो जाता है।", reload: "दोबारा खोलें" },
  mr: { title: "काहीतरी चुकलं", body: "तुम्ही केलेलं काहीही हरवलेलं नाही. पान पुन्हा उघडल्यावर बहुतेक वेळा सगळं ठीक होतं.", reload: "पुन्हा उघडा" },
  bn: { title: "কিছু একটা গোলমাল হয়েছে", body: "আপনার করা কিছুই হারায়নি। পাতাটা আবার খুললে সাধারণত সব ঠিক হয়ে যায়।", reload: "আবার খুলুন" },
  pa: { title: "ਕੁਝ ਗੜਬੜ ਹੋ ਗਈ", body: "ਤੁਹਾਡਾ ਕੀਤਾ ਹੋਇਆ ਕੁਝ ਵੀ ਗੁਆਚਿਆ ਨਹੀਂ। ਪੰਨਾ ਦੁਬਾਰਾ ਖੋਲ੍ਹਣ ਨਾਲ ਅਕਸਰ ਸਭ ਠੀਕ ਹੋ ਜਾਂਦਾ ਹੈ।", reload: "ਦੁਬਾਰਾ ਖੋਲ੍ਹੋ" },
} as const;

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
    const language = document.documentElement.lang.slice(0, 2);
    const says =
      language === "hi" || language === "mr" || language === "pa" || language === "bn" ? SAYS[language] : SAYS.en;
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
