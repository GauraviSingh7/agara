import { useWords } from "../../voice/words";

const en = {
  title: "Google Calendar",
  why: "Your agent can then tell you what you have planned, only offer times when you're free, and add a Google Meet link to your calls. Nobody else sees your calendar.",
  connect: "Connect Google Calendar",
  connected: (email: string | null) => (email ? `Connected as ${email}` : "Connected"),
  disconnect: "Disconnect",
  failed: "Your calendar wasn't connected. Please try again.",
  incomplete:
    "Google needs both calendar boxes ticked. Please try again, and tick them on Google's page.",
  viewTitle: "Your calendar",
  linkToSee: "Link your Google Calendar to see your week, and the times you are free, here.",
  notSetUp: "Linking a calendar isn't set up on this server yet.",
  signInNote: "If this is blank, sign in to Google in this browser.",
  frameTitle: "Your Google Calendar, this week",
  views: { WEEK: "Week", AGENDA: "Agenda", MONTH: "Month" },
  frameTitles: {
    WEEK: "Your Google Calendar, this week",
    AGENDA: "Your Google Calendar, what's coming up",
    MONTH: "Your Google Calendar, this month",
  },
  openGoogle: "Open in Google Calendar",
  fromGoogle: "From your Google Calendar. Only you see it.",
  unreachable: "We can't reach your calendar right now.",
  tryAgain: "Try again",
};

const hi: typeof en = {
  title: "Google Calendar",
  why: "फिर एजेंट बता सकेगा कि आपका क्या प्लान है, सिर्फ़ आपके ख़ाली समय सुझाएगा, और कॉल में Google Meet का लिंक जोड़ेगा। आपका कैलेंडर किसी और को नहीं दिखता।",
  connect: "Google Calendar जोड़ें",
  connected: (email) => (email ? `${email} से जुड़ा है` : "जुड़ा है"),
  disconnect: "हटाएँ",
  failed: "कैलेंडर नहीं जुड़ पाया। फिर से कोशिश कीजिए।",
  incomplete: "Google के पेज पर कैलेंडर के दोनों बॉक्स चुनने होंगे। फिर से कोशिश कीजिए।",
  viewTitle: "आपका कैलेंडर",
  linkToSee: "अपना हफ़्ता और अपने ख़ाली समय यहाँ देखने के लिए Google Calendar जोड़िए।",
  notSetUp: "इस सर्वर पर कैलेंडर जोड़ना अभी तैयार नहीं है।",
  signInNote: "अगर यह ख़ाली दिखे, तो इस ब्राउज़र में Google में साइन इन कीजिए।",
  frameTitle: "आपका Google Calendar, इस हफ़्ते",
  views: { WEEK: "हफ़्ता", AGENDA: "आगे क्या है", MONTH: "महीना" },
  frameTitles: {
    WEEK: "आपका Google Calendar, इस हफ़्ते",
    AGENDA: "आपका Google Calendar, आगे क्या है",
    MONTH: "आपका Google Calendar, इस महीने",
  },
  openGoogle: "Google Calendar में खोलें",
  fromGoogle: "आपके Google Calendar से। यह सिर्फ़ आपको दिखता है।",
  unreachable: "अभी आपका कैलेंडर नहीं खुल पा रहा।",
  tryAgain: "फिर से कोशिश करें",
};

export const useCalendarWords = () => (useWords().locale.startsWith("hi") ? hi : en);
