import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { ErrorBoundary } from "../src/ui/ErrorBoundary";

function Broken(): never {
  throw new Error("this page could not be drawn");
}

let reload: ReturnType<typeof vi.fn>;
const place = window.location;

beforeEach(() => {
  // React and the boundary both write what failed to the console. That is as it should be, and not for a test run.
  vi.spyOn(console, "error").mockImplementation(() => {});
  reload = vi.fn();
  Object.defineProperty(window, "location", { configurable: true, value: { ...place, reload } });
});

afterEach(() => {
  Object.defineProperty(window, "location", { configurable: true, value: place });
  document.documentElement.lang = "";
  vi.restoreAllMocks();
});

test("a page that works is shown as it is", () => {
  render(
    <ErrorBoundary>
      <p>All is well</p>
    </ErrorBoundary>,
  );
  expect(screen.getByText("All is well")).toBeTruthy();
  expect(screen.queryByRole("alert")).toBeNull();
});

test("a page that fails to draw says so and offers to reload, instead of going blank", async () => {
  render(
    <ErrorBoundary>
      <Broken />
    </ErrorBoundary>,
  );
  expect(screen.getByRole("alert").textContent).toContain("Something went wrong");
  await userEvent.click(screen.getByRole("button", { name: "Reload" }));
  expect(reload).toHaveBeenCalledOnce();
});

test("it is said in Hindi on a page in Hindi", () => {
  document.documentElement.lang = "hi-IN";
  render(
    <ErrorBoundary>
      <Broken />
    </ErrorBoundary>,
  );
  expect(screen.getByRole("button", { name: "दोबारा खोलें" })).toBeTruthy();
});

test("it is said in English on any language it does not have, and does not need the app's words to do so", () => {
  document.documentElement.lang = "ta-IN";
  render(
    <ErrorBoundary>
      <Broken />
    </ErrorBoundary>,
  );
  expect(screen.getByRole("button", { name: "Reload" })).toBeTruthy();
});

test("the failure is kept in the console for whoever looks into it", () => {
  render(
    <ErrorBoundary>
      <Broken />
    </ErrorBoundary>,
  );
  const said = vi.mocked(console.error).mock.calls.map((call) => String(call[0]));
  expect(said.some((line) => line.includes("The page failed to draw"))).toBe(true);
});
