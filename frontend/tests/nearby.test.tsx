import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { latLngToCell } from "h3-js";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, expect, test, vi } from "vitest";
import type { Friend } from "../src/features/home/data";
import { PeopleBook } from "../src/features/home/PeopleBook";
import type { NearbyState } from "../src/features/nearby/api";
import { WordsProvider, wordsFor } from "../src/voice/words";
import { json } from "./media";

const LAT = 12.9716;
const LNG = 77.6412;
const RIYA: Friend = { id: "p1", name: "Riya", nextCall: null, hasApp: true };

let state: NearbyState;
let calls: { path: string; method: string; body: string }[];
let matched: boolean;

beforeEach(() => {
  state = { on: true, pressed_until: null, can_press: true, press_again_on: null };
  calls = [];
  matched = false;
  vi.stubGlobal("fetch", async (path: string, init?: RequestInit) => {
    const method = init?.method ?? "GET";
    calls.push({ path, method, body: String(init?.body ?? "") });
    if (path === "/v1/places/areas") return json([{ id: "indiranagar", name: "Indiranagar" }]);
    if (method === "DELETE") return new Response(null, { status: 204 });
    if (method === "PUT") state = { ...state, on: true, can_press: true };
    if (method === "POST") {
      state = { ...state, pressed_until: "2026-12-27T13:30:00Z", can_press: false };
      return json({ matched, line: "English from the server" });
    }
    return json(state);
  });
});

/** A phone that answers a single request for its position. */
function phone(answer: "allowed" | "refused") {
  const getCurrentPosition = vi.fn((found: PositionCallback, failed: PositionErrorCallback) => {
    if (answer === "refused") failed({ code: 1 } as GeolocationPositionError);
    else found({ coords: { latitude: LAT, longitude: LNG } } as GeolocationPosition);
  });
  const watchPosition = vi.fn();
  Object.defineProperty(navigator, "geolocation", {
    configurable: true,
    value: { getCurrentPosition, watchPosition },
  });
  return { getCurrentPosition, watchPosition };
}

function open(friend = RIYA, language = "en") {
  render(
    <WordsProvider value={wordsFor(language)}>
      <MemoryRouter>
        <PeopleBook name="Om" friends={[friend]} onSchedule={() => {}} onRemind={() => {}} />
      </MemoryRouter>
    </WordsProvider>,
  );
}

const button = (name: string | RegExp) => screen.getByRole("button", { name });
const openPanel = () => fireEvent.click(button("Up for a plan?"));
const presses = () => calls.filter((call) => call.method === "POST");

test("only for someone who has the app, and nothing is asked until opened", () => {
  open({ ...RIYA, hasApp: false });
  expect(screen.queryByRole("button", { name: "Up for a plan?" })).toBeNull();
  expect(calls).toEqual([]);
});

test("what a match gives away is said before it is switched on, with an age tick", async () => {
  state = { on: false, pressed_until: null, can_press: false, press_again_on: null };
  open();
  openPanel();
  await screen.findByText("Before you switch it on");
  expect(screen.getByText(/usually within about 5 km/)).toBeTruthy();
  expect(screen.getByText(/when the other pressed/)).toBeTruthy();
  expect(button("Switch it on")).toHaveProperty("disabled", true);
  fireEvent.click(screen.getByLabelText("I'm 18 or older"));
  fireEvent.click(button("Switch it on"));
  await screen.findByText("Choose an area");
  expect(calls.find((call) => call.method === "PUT")?.body).toBe('{"adult":true}');
});

test("an area and until when, then stop", async () => {
  const geo = phone("allowed");
  open();
  openPanel();
  await screen.findByRole("option", { name: "Indiranagar" });
  fireEvent.change(screen.getByLabelText("Area"), { target: { value: "indiranagar" } });
  fireEvent.click(button("I'm up for it here"));
  await screen.findByText("No plan yet. I'll suggest something if it lines up.");
  expect(JSON.parse(presses()[0]!.body)).toEqual({ area: "indiranagar", until: expect.any(String) });
  expect(screen.getByText(/You're up for a plan until/)).toBeTruthy();
  expect(geo.getCurrentPosition).not.toHaveBeenCalled();
  fireEvent.click(button("Stop"));
  await waitFor(() =>
    expect(calls.some((call) => call.method === "DELETE" && call.path.endsWith("/press"))).toBe(true),
  );
});

test("the position is read once, on a tap, and only a map cell leaves the phone", async () => {
  const geo = phone("allowed");
  const logged = [vi.spyOn(console, "log"), vi.spyOn(console, "warn"), vi.spyOn(console, "error")];
  matched = true;
  open();
  openPanel();
  await screen.findByText("Or use your phone's position");
  expect(geo.getCurrentPosition).not.toHaveBeenCalled();
  fireEvent.click(button("Use my position"));
  await screen.findByText("You're both up for a plan.");

  expect(geo.getCurrentPosition).toHaveBeenCalledTimes(1);
  expect(geo.watchPosition).not.toHaveBeenCalled();
  const body = JSON.parse(presses()[0]!.body);
  expect(Object.keys(body).sort()).toEqual(["cell", "until"]);
  expect(body.cell).toBe(latLngToCell(LAT, LNG, 7));
  const everything = JSON.stringify([calls, { ...localStorage }, { ...sessionStorage }]);
  expect(everything).not.toMatch(/12\.97|77\.64|latitude|longitude/);
  logged.forEach((spy) => expect(spy).not.toHaveBeenCalled());
});

test("a refused position is said kindly, and the area way still works", async () => {
  phone("refused");
  open();
  openPanel();
  await screen.findByText("Or use your phone's position");
  fireEvent.click(button("Use my position"));
  await screen.findByText(/choose an area instead/);
  expect(presses()).toEqual([]);
  expect(document.activeElement).toBe(screen.getByLabelText("Area"));
});

test("used up for now", async () => {
  state = { on: true, pressed_until: null, can_press: false, press_again_on: "2026-12-29" };
  open();
  openPanel();
  await screen.findByText("You can press again on 29 December.");
  expect(screen.queryByText("Choose an area")).toBeNull();
});

test("Hindi", async () => {
  open(RIYA, "hi");
  fireEvent.click(button("मिलने का मन है?"));
  await screen.findByText("इलाक़ा चुनें");
});
