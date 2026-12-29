import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { expect, test, vi } from "vitest";
import type { GuestMoment, GuestThought } from "../src/features/guest/api";
import { GuestPage } from "../src/features/guest/GuestPage";
import { json } from "./media";

const thought = (changes: Partial<GuestThought> = {}): GuestThought => ({
  from_name: "Om",
  from_photo_url: null,
  from_phone: null,
  nickname: "Dadi",
  listener_language: "hi-IN",
  page_language: "hi-IN",
  kind: "voice",
  voice_url: "/f/voice.webm?sig=1",
  duration_ms: 4000,
  photo_url: null,
  words: "I reached home",
  words_language: "en-IN",
  translation: "मैं घर पहुँच गया",
  read_aloud_url: "/f/aloud-1.mp3?sig=1",
  words_state: "ready",
  sent_at: "2026-12-26T10:00:00Z",
  replied: false,
  moment: null,
  ...changes,
});

function serve(answer: () => Response, onReply: () => Response = () => json({}, 201)) {
  const replies: FormData[] = [];
  vi.stubGlobal("fetch", async (path: string, init?: RequestInit) => {
    if (!path.endsWith("/reply")) return answer();
    replies.push(init?.body as FormData);
    return onReply();
  });
  return replies;
}

const show = (token = "abc") => render(<GuestPage token={token} firstLanguage="en" />);

test("the real voice comes first, then the words in her language", async () => {
  serve(() => json(thought()));
  show();
  // Wait for the page to be fully there. The first button can appear before the second does.
  await screen.findByText("मैं घर पहुँच गया");
  const buttons = screen.getAllByRole("button").map((button) => button.textContent);
  expect(buttons[0]).toContain("Om की आवाज़ सुनिए");
  expect(buttons[1]).toContain("पढ़कर सुनाइए");
  expect(screen.getByText("मैं घर पहुँच गया").lang).toBe("hi-IN");
  expect(screen.getByText("यह कंप्यूटर की आवाज़ है, Om की नहीं।")).toBeTruthy();
  await waitFor(() => expect(document.documentElement.lang).toBe("hi-IN"));
});

test("the page says what it never asks for, in her language", async () => {
  serve(() => json(thought()));
  show();
  expect(await screen.findByText("यह पेज कभी पैसे, कोई कोड या पासवर्ड नहीं माँगता।")).toBeTruthy();
});

test("she can call Om in one tap, only when Om shared a number", async () => {
  serve(() => json(thought()));
  const { unmount } = show();
  await screen.findByText("मैं घर पहुँच गया");
  expect(screen.queryByRole("link")).toBeNull();
  unmount();

  serve(() => json(thought({ from_phone: "+919876543210" })));
  show();
  const call = await screen.findByRole("link", { name: "Om को फ़ोन करें" });
  expect(call.getAttribute("href")).toBe("tel:+919876543210");
});

test("a voice opens at once and its words arrive later", async () => {
  let answer = thought({ words: null, translation: null, read_aloud_url: null, words_state: "pending" });
  serve(() => json(answer));
  show();
  expect(await screen.findByText("Om की आवाज़ सुनिए")).toBeTruthy();
  expect(screen.getByText("शब्द लिखे जा रहे हैं…")).toBeTruthy();
  answer = thought();
  expect(await screen.findByText("मैं घर पहुँच गया", {}, { timeout: 3000 })).toBeTruthy();
});

test("she answers by voice without an account", async () => {
  const replies = serve(() => json(thought()));
  show();
  fireEvent.click(await screen.findByRole("button", { name: "बोलकर जवाब दें" }));
  fireEvent.click(screen.getByRole("button", { name: "हाँ, ठीक है" }));
  await act(async () => fireEvent.click(screen.getByRole("button", { name: "बोलना शुरू करें" })));
  fireEvent.click(screen.getByRole("button", { name: "बोलना ख़त्म करें" }));
  expect(replies).toHaveLength(0);
  fireEvent.click(screen.getByRole("button", { name: "भेजें" }));
  expect(await screen.findByText("Om तक पहुँच गया")).toBeTruthy();
  expect(replies[0]?.get("kind")).toBe("voice");
  expect(replies[0]?.get("file")).toBeInstanceOf(Blob);
  expect(replies[0]?.get("agrees")).toBe("true");
});

test("a written answer goes too, and a refusal keeps what she wrote", async () => {
  let reply = () => json({ detail: "Please wait." }, 429);
  const replies = serve(
    () => json(thought()),
    () => reply(),
  );
  show();
  fireEvent.click(await screen.findByRole("button", { name: "लिखकर जवाब दें" }));
  fireEvent.click(screen.getByRole("button", { name: "हाँ, ठीक है" }));
  const box = screen.getByRole<HTMLTextAreaElement>("textbox");
  fireEvent.change(box, { target: { value: "ठीक है बेटा" } });
  fireEvent.click(screen.getByRole("button", { name: "भेजें" }));
  expect((await screen.findByRole("alert")).textContent).toBe("Please wait.");
  expect(box.value).toBe("ठीक है बेटा");

  reply = () => json({}, 201);
  fireEvent.click(screen.getByRole("button", { name: "भेजें" }));
  expect(await screen.findByText("Om तक पहुँच गया")).toBeTruthy();
  expect(replies[1]?.get("words")).toBe("ठीक है बेटा");
});

test("an answer given offline is sent when the connection returns", async () => {
  let isOnline = false;
  serve(
    () => json(thought()),
    () => {
      if (!isOnline) throw new TypeError("offline");
      return json({}, 201);
    },
  );
  show("offline-link");
  fireEvent.click(await screen.findByRole("button", { name: "लिखकर जवाब दें" }));
  fireEvent.click(screen.getByRole("button", { name: "हाँ, ठीक है" }));
  fireEvent.change(screen.getByRole("textbox"), { target: { value: "ठीक है" } });
  fireEvent.click(screen.getByRole("button", { name: "भेजें" }));
  expect(await screen.findByText("आपके फ़ोन में सुरक्षित है")).toBeTruthy();

  isOnline = true;
  window.dispatchEvent(new Event("online"));
  expect(await screen.findByText("Om तक पहुँच गया")).toBeTruthy();
});

test("a dead link explains itself, and no signal offers another try", async () => {
  serve(() => json({ detail: "gone" }, 410));
  const { unmount } = show();
  expect(await screen.findByText("This letter can't be opened")).toBeTruthy();
  expect(screen.queryByRole("button", { name: "Try again" })).toBeNull();
  unmount();

  let answer = () => Promise.reject<Response>(new TypeError("offline"));
  vi.stubGlobal("fetch", () => answer());
  show();
  const again = await screen.findByRole("button", { name: "Try again" });
  answer = async () => json(thought());
  fireEvent.click(again);
  await waitFor(() => expect(screen.getByText("Om की आवाज़ सुनिए")).toBeTruthy());
});

/** Serves a letter, and notes every call that is not for opening it. */
function serveAll(letter: () => Response, others: (method: string) => Response | Promise<Response>) {
  const calls: string[] = [];
  vi.stubGlobal("fetch", async (path: string, init?: RequestInit) => {
    if (!path.endsWith("/reply")) return letter();
    calls.push(`${init?.method} ${path}`);
    return others(init?.method ?? "GET");
  });
  return calls;
}

const press = (name: string) => fireEvent.click(screen.getByRole("button", { name }));
const done = () => new Response(null, { status: 204 });

test("nothing opens before she says yes, and a no goes back", async () => {
  serve(() => json(thought()));
  show();
  for (const way of ["बोलकर जवाब दें", "लिखकर जवाब दें"]) {
    fireEvent.click(await screen.findByRole("button", { name: way }));
    expect(screen.getByText("जवाब देने से पहले")).toBeTruthy();
    expect(screen.getByText(/Sarvam AI/)).toBeTruthy();
    expect(screen.queryByRole("textbox")).toBeNull();
    expect(screen.queryByRole("button", { name: "बोलना शुरू करें" })).toBeNull();
    press("नहीं, वापस जाएँ");
  }
  // One yes is enough for this visit.
  press("लिखकर जवाब दें");
  press("हाँ, ठीक है");
  press("वापस जाएँ");
  press("लिखकर जवाब दें");
  expect(screen.getByRole("textbox")).toBeTruthy();
});

test("the next visit asks again", async () => {
  serve(() => json(thought()));
  const { unmount } = show();
  fireEvent.click(await screen.findByRole("button", { name: "लिखकर जवाब दें" }));
  press("हाँ, ठीक है");
  unmount();
  show();
  fireEvent.click(await screen.findByRole("button", { name: "लिखकर जवाब दें" }));
  expect(screen.queryByRole("textbox")).toBeNull();
});

test("she can delete her answer, after being asked once", async () => {
  const calls = serveAll(() => json(thought({ replied: true })), done);
  show();
  fireEvent.click(await screen.findByRole("button", { name: "मेरा जवाब हटाएँ" }));
  press("नहीं, रहने दें");
  expect(calls).toEqual([]);
  press("मेरा जवाब हटाएँ");
  press("हाँ, हटाएँ");
  expect(await screen.findByText("आपका जवाब हट गया")).toBeTruthy();
  expect(calls).toEqual(["DELETE /v1/guest/abc/reply"]);
  press("एक और जवाब भेजें");
  expect(screen.getByRole("button", { name: "बोलकर जवाब दें" })).toBeTruthy();
});

test("a delete that did not arrive never looks done", async () => {
  let answer = () => Promise.reject<Response>(new TypeError("offline"));
  serveAll(
    () => json(thought({ replied: true })),
    () => answer(),
  );
  show();
  fireEvent.click(await screen.findByRole("button", { name: "मेरा जवाब हटाएँ" }));
  press("हाँ, हटाएँ");
  expect((await screen.findByRole("alert")).textContent).toContain("जवाब अभी नहीं हटा");
  answer = async () => done();
  press("हाँ, हटाएँ");
  expect(await screen.findByText("आपका जवाब हट गया")).toBeTruthy();
});

test("an answer still waiting on her phone is not sent after she deletes it", async () => {
  let isOnline = false;
  const calls = serveAll(
    () => json(thought()),
    (method) => {
      if (!isOnline) throw new TypeError("offline");
      return method === "DELETE" ? done() : json({}, 201);
    },
  );
  show("waiting-link");
  fireEvent.click(await screen.findByRole("button", { name: "लिखकर जवाब दें" }));
  press("हाँ, ठीक है");
  fireEvent.change(screen.getByRole("textbox"), { target: { value: "ठीक है" } });
  press("भेजें");
  await screen.findByText("आपके फ़ोन में सुरक्षित है");
  press("मेरा जवाब हटाएँ");
  press("हाँ, हटाएँ");
  await screen.findByRole("alert");

  calls.length = 0;
  isOnline = true;
  window.dispatchEvent(new Event("online"));
  press("हाँ, हटाएँ");
  expect(await screen.findByText("आपका जवाब हट गया")).toBeTruthy();
  expect(calls).toEqual(["DELETE /v1/guest/waiting-link/reply"]);
});

test("she can still take her answer back once the letter is closed", async () => {
  const calls = serveAll(() => json({ detail: "gone" }, 410), done);
  const { unmount } = show();
  fireEvent.click(await screen.findByRole("button", { name: "Delete my answer" }));
  press("Yes, delete it");
  expect(await screen.findByText("Your answer is deleted")).toBeTruthy();
  expect(calls).toHaveLength(1);
  unmount();

  // There was never such a letter, so there is nothing to delete.
  serve(() => json({ detail: "no" }, 404));
  show();
  await screen.findByText("This letter can't be opened");
  expect(screen.queryByRole("button")).toBeNull();
});

const TIMES = ["2026-12-27T13:30:00Z", "2026-12-28T04:30:00Z"];
const question: GuestMoment = {
  minutes: 20,
  way: "meet",
  place: null,
  options: TIMES,
  chosen_start: null,
  none_suited: false,
  join_url: null,
};

/** Serves a letter with a question in it, and answers each tap with `settled`. */
function serveQuestion(settled: () => Response) {
  const taps: unknown[] = [];
  vi.stubGlobal("fetch", async (path: string, init?: RequestInit) => {
    if (!path.endsWith("/time")) return json(thought({ moment: question }));
    taps.push(JSON.parse(String(init?.body)));
    return settled();
  });
  return taps;
}

test("Dadi taps a time, and sees what was agreed", async () => {
  const link = "https://meet.google.com/abc-defg-hij";
  const taps = serveQuestion(() =>
    json({ ...question, options: [], chosen_start: TIMES[0], join_url: link }),
  );
  show();
  expect(await screen.findByText("Om से 20 मिनट कब बात हो सकती है?")).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: /रविवार, 27 दिसंबर/ }));

  expect(await screen.findByText("Om से बात तय हो गई")).toBeTruthy();
  expect(screen.getByText(/रविवार, 27 दिसंबर, शाम .*बजे/)).toBeTruthy();
  expect(screen.getByRole("link", { name: "कॉल में जुड़ें" }).getAttribute("href")).toBe(link);
  expect(taps).toEqual([{ start: TIMES[0] }]);
});

test("when no time suits, Dadi is asked to say when", async () => {
  const taps = serveQuestion(() => json({ ...question, options: [], none_suited: true }));
  show();
  fireEvent.click(await screen.findByRole("button", { name: "इनमें से कोई नहीं" }));
  expect(await screen.findByText("इनमें से कोई समय ठीक नहीं")).toBeTruthy();
  expect(taps).toEqual([{ start: null }]);
  // She can still answer in her own voice.
  expect(screen.getByRole("button", { name: "बोलकर जवाब दें" })).toBeTruthy();
});

test("a tap that did not arrive can be tried again, in her own language", async () => {
  serveQuestion(() => json({ detail: "That time has passed." }, 422));
  show();
  fireEvent.click(await screen.findByRole("button", { name: /रविवार/ }));
  expect((await screen.findByRole("alert")).textContent).toBe("जवाब नहीं गया। फिर से कोशिश करें।");
  expect(screen.getByRole("button", { name: /रविवार/ })).toHaveProperty("disabled", false);
});

const meeting: GuestMoment = {
  ...question,
  way: "in_person",
  minutes: 90,
  place: { kind: "named", words: "Blue Tokai", map_url: "https://maps.example/blue-tokai" },
};

/** Words that would make a meeting sound like a call, in either language. */
const OF_A_CALL = /call|ring|phone near|join|video|minutes|कॉल|फ़ोन पास|फ़ोन करें|मिनट|बात/i;

function serveMeeting(language: string, moment: GuestMoment, settled = moment) {
  // Her page never gets a number for a meeting, and a text has no talk of its own.
  const letter = thought({
    listener_language: language,
    page_language: language,
    kind: "text",
    voice_url: null,
    words: "See you?",
    translation: null,
    read_aloud_url: null,
    moment,
  });
  vi.stubGlobal("fetch", async (path: string) =>
    path.endsWith("/time") ? json(settled) : json(letter),
  );
}

test.each([
  ["en-IN", "Om wants to meet you", "At Blue Tokai", "Open in Maps", "You will meet Om"],
  ["hi-IN", "Om को आपसे मिलना है", "जगह: Blue Tokai", "नक्शे में देखें", "Om से मिलना तय हो गया"],
])("a meeting says so and where, and nothing of a call (%s)", async (code, ...lines) => {
  const [asked, at, map, agreed] = lines as [string, string, string, string];
  serveMeeting(code, meeting, { ...meeting, options: [], chosen_start: TIMES[0]! });
  show();
  expect(await screen.findByText(asked)).toBeTruthy();
  expect(screen.getByText(at, { exact: false })).toBeTruthy();
  expect(screen.getByRole("link", { name: map }).getAttribute("href")).toBe(meeting.place!.map_url);
  expect(document.body.textContent).not.toMatch(OF_A_CALL);

  fireEvent.click(screen.getByRole("button", { name: /27/ }));
  expect(await screen.findByText(agreed)).toBeTruthy();
  expect(screen.getByText(at, { exact: false })).toBeTruthy();
  expect(screen.getByText(/27 (December|दिसंबर)/)).toBeTruthy();
  expect(screen.getAllByRole("link")).toHaveLength(1);
  expect(document.body.textContent).not.toMatch(OF_A_CALL);
});

test.each([
  [{ kind: "near", words: "near the station", map_url: null }, "Near the station"],
  [{ kind: "my_home", words: null, map_url: null }, "At your home"],
  [{ kind: "their_home", words: null, map_url: null }, "At Om's home"],
  [{ kind: "open", words: null, map_url: null }, "Place not decided yet"],
] as const)("a meeting's place reads %o", async (place, line) => {
  serveMeeting("en-IN", { ...meeting, place });
  show();
  expect(await screen.findByText(line)).toBeTruthy();
  expect(screen.queryByRole("link")).toBeNull();
  expect(document.body.textContent).not.toMatch(OF_A_CALL);
});

test("a meeting with no time that suits asks her to say when, with no talk of a call", async () => {
  serveMeeting("en-IN", { ...meeting, options: [], none_suited: true });
  show();
  expect(await screen.findByText("Tell Om below when you are free.")).toBeTruthy();
  expect(document.body.textContent).not.toMatch(OF_A_CALL);
});

test("a call says nothing of a place", async () => {
  serveQuestion(() => json({ ...question, options: [], chosen_start: TIMES[0] }));
  show();
  fireEvent.click(await screen.findByRole("button", { name: /रविवार/ }));
  expect(await screen.findByText("उस समय फ़ोन पास रखिए।")).toBeTruthy();
  expect(document.querySelector(".meeting-place")).toBeNull();
});

// Reading the question aloud, with the voice already on the phone.

function stubSpeech(voices: { lang: string }[]) {
  const spoken: { text: string; lang: string }[] = [];
  const synth = {
    getVoices: () => voices,
    speak: (line: { text: string; lang: string }) => spoken.push({ text: line.text, lang: line.lang }),
    cancel: () => {},
  };
  vi.stubGlobal("speechSynthesis", synth);
  vi.stubGlobal("SpeechSynthesisUtterance", function (this: { text: string }, text: string) {
    this.text = text;
  });
  Object.defineProperty(window, "speechSynthesis", { value: synth, configurable: true });
  return spoken;
}

test("a phone that has a Hindi voice can read the question and the times aloud", async () => {
  const spoken = stubSpeech([{ lang: "hi-IN" }]);
  serveQuestion(() => json(question));
  show();
  fireEvent.click(await screen.findByRole("button", { name: "सुनें" }));
  expect(spoken).toHaveLength(1);
  expect(spoken[0]?.lang).toBe("hi-IN");
  expect(spoken[0]?.text).toContain("Om से 20 मिनट कब बात हो सकती है?");
  expect(spoken[0]?.text).toMatch(/रविवार, 27 दिसंबर/);
  expect(screen.getByRole("button", { name: "रोकें" })).toBeTruthy();
});

test("a phone with no Hindi voice is not offered the button, rather than an English accent on Hindi", async () => {
  stubSpeech([{ lang: "en-US" }]);
  serveQuestion(() => json(question));
  show();
  await screen.findByText("Om से 20 मिनट कब बात हो सकती है?");
  expect(screen.queryByRole("button", { name: "सुनें" })).toBeNull();
});
