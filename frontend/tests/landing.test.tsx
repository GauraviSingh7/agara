import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, test, vi } from "vitest";
import { SignInScreen } from "../src/features/auth/SignInScreen";

const landing = (isDemo: boolean, onSignIn = vi.fn(async () => {})) => {
  render(<SignInScreen isDemo={isDemo} hasFailed={false} onSignIn={onSignIn} />);
  return onSignIn;
};

test("the first thing on the page says what Agara is for, warmly", () => {
  landing(false);
  const heading = screen.getByRole("heading", { level: 1 });
  expect(heading.textContent).toBe("A little help remembering. A little more time together.");
  expect(
    screen.getByText(
      "Agara helps your family stay connected, remember important moments and make plans without the back-and-forth.",
    ),
  ).toBeTruthy();
});

test("getting started is the first button, so nobody has to scroll to sign in", async () => {
  const onSignIn = landing(false);
  const [first] = screen.getAllByRole("button");
  expect(first?.textContent).toBe("Get started with Agara");
  await userEvent.click(first!);
  expect(onSignIn).toHaveBeenCalledOnce();
});

test("in the demo, getting started leads to choosing who to be", () => {
  landing(true);
  const start = screen.getByRole("link", { name: "Get started with Agara" });
  expect(start.getAttribute("href")).toBe("#sign-in");
  expect(screen.getByRole("button", { name: "Try it as Om" })).toBeTruthy();
});

test("a family noticeboard shows what Agara helps with", () => {
  landing(false);
  const board = screen.getByRole("region", { name: "Family noticeboard" });
  for (const note of ["Call Dadi this evening ❤️", "Riya's birthday", "Sunday family dinner at 8", "— Mom"]) {
    expect(within(board).getByText(note, { exact: false })).toBeTruthy();
  }
});

test("the little things it remembers are shown as a scrapbook", () => {
  landing(false);
  const book = screen.getByRole("region", { name: "Because the little things matter." });
  for (const thing of [
    "Dadi likes evening calls",
    "Riya's birthday is on 4 March",
    "Papa prefers morning reminders",
    "Sunday family dinner at 8",
  ]) {
    expect(within(book).getByText(thing)).toBeTruthy();
  }
});

test("the title is colourful: a few words are marked like on a note", () => {
  landing(false);
  const marked = screen.getByRole("heading", { level: 1 }).querySelectorAll("[data-tone]");
  expect([...marked].map((word) => word.textContent)).toEqual(["help", "remembering.", "time together."]);
});

test("real family photos are pinned round the title, with nothing for a screen reader to trip on", () => {
  landing(false);
  const board = screen.getByRole("region", { name: "Family noticeboard" });
  const photos = board.querySelectorAll("img");
  expect(photos.length).toBeGreaterThanOrEqual(5);
  for (const photo of photos) {
    expect(photo.getAttribute("src")).toMatch(/^\/photos\/.+\.jpg$/);
    expect(photo.getAttribute("alt")).toBe("");
  }
});

test("getting started sits right under the title", () => {
  landing(false);
  const title = screen.getByRole("heading", { level: 1 });
  const start = screen.getByRole("button", { name: "Get started with Agara" });
  expect(title.compareDocumentPosition(start) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  expect(title.parentElement?.contains(start)).toBe(true);
});
