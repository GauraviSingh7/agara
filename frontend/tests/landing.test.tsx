import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, test, vi } from "vitest";
import { SignInScreen } from "../src/features/auth/SignInScreen";
import { DEMO_PEOPLE } from "../src/features/auth/session";

test("reloads cycle through matching family moments, then return to honey", async () => {
  sessionStorage.removeItem("agara-garden");
  for (const [color, image, title, phrase] of [
    ["honey", "banyan", "Make time for family.", "time to call"],
    ["sky", "elephant-bird", "Share a silly story.", "call with Dad"],
    ["meadow", "rotis", "What’s cooking?", "call Mum"],
    ["honey", "banyan", "Make time for family.", "time to call"],
  ] as const) {
    vi.resetModules();
    const { SignInScreen: Welcome } = await import("../src/features/auth/SignInScreen");
    const view = render(<Welcome isDemo={false} hasFailed={false} onSignIn={vi.fn()} />);
    const page = screen.getByRole("main");
    expect(page.dataset.garden).toBe(color);
    expect(page.querySelector("img")?.getAttribute("src")).toBe(`/${image}.webp`);
    expect(screen.getByRole("heading").textContent).toBe(title);
    expect(page.textContent).toContain(phrase);
    view.unmount();
  }
});

test("one family welcome with a direct Google sign-in and privacy link", async () => {
  const onSignIn = vi.fn(async () => {});
  render(<SignInScreen isDemo={false} hasFailed={false} onSignIn={onSignIn} />);
  expect(screen.getByRole("heading").textContent).toBe("Make time for family.");
  expect(screen.getByRole("link", { name: "Privacy" }).getAttribute("href")).toBe("/privacy.html");
  expect(screen.queryByRole("img")).toBeNull();
  const button = screen.getByRole("button", { name: "Continue with Google" });
  await userEvent.click(button);
  expect(onSignIn).toHaveBeenCalledOnce();
  expect(button.hasAttribute("disabled")).toBe(true);
});

test.each(DEMO_PEOPLE)("choose $name directly on the demo welcome", async person => {
  const onSignIn = vi.fn(async () => {});
  render(<SignInScreen isDemo hasFailed={false} onSignIn={onSignIn} />);
  await userEvent.click(screen.getByRole("button", { name: "Try it as " + person.name }));
  expect(onSignIn).toHaveBeenCalledWith(person.id);
});

test("failed sign-in can be retried without leaving the page", async () => {
  const onSignIn = vi.fn(async () => {}).mockRejectedValueOnce(new Error());
  render(<SignInScreen isDemo={false} hasFailed={false} onSignIn={onSignIn} />);
  const button = screen.getByRole("button");
  await userEvent.click(button);
  expect(await screen.findByRole("alert")).toBeTruthy();
  await userEvent.click(button);
  expect(onSignIn).toHaveBeenCalledTimes(2);
  expect(screen.queryByRole("alert")).toBeNull();
});
