import { act, render, renderHook, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, useLocation } from "react-router-dom";
import { beforeEach, expect, test, vi } from "vitest";
import { SignInScreen } from "../src/features/auth/SignInScreen";
import { openSession } from "../src/features/auth/session";
import { DemoBar } from "../src/features/demo/DemoBar";
import { type SignedIn, useAccount } from "../src/features/auth/useAccount";
import * as visit from "../src/features/demo/visit";
import { baseOf } from "../src/voice/base";
import { request } from "../src/voice/http";

const { demoPeople } = visit;
const PEOPLE = [
  { id: "a", name: "Aarav" },
  { id: "r", name: "Riya" },
];
const VISIT = { is_demo: true, is_visitor_demo: true, supabase_url: "", supabase_key: "" };

beforeEach(() => {
  sessionStorage.clear();
  history.replaceState(null, "", "/");
});

const serve = () => {
  const fetched = vi.fn(async (..._asked: [string, RequestInit?]) => Response.json({ people: PEOPLE }));
  vi.stubGlobal("fetch", fetched);
  return fetched;
};

test("only the demo's own address counts as the demo", () => {
  expect([baseOf("/demo"), baseOf("/demo/board")]).toEqual(["/demo", "/demo"]);
  expect([baseOf("/"), baseOf("/demos"), baseOf("/g/demo")]).toEqual(["", "", ""]);
});

test("at /demo, everything is asked of the demo", async () => {
  const fetched = serve();
  await request("/v1/home");
  history.replaceState(null, "", "/demo/board");
  await request("/v1/home");
  expect(fetched.mock.calls.map(([path]) => path)).toEqual(["/v1/home", "/demo/v1/home"]);
});

test("opening it starts one visit, as its first person", async () => {
  const fetched = serve();
  const session = await openSession(VISIT);
  expect(await Promise.all([session.isSignedIn(), session.isSignedIn()])).toEqual([true, true]);
  expect(fetched).toHaveBeenCalledTimes(1);
  expect(await session.headers()).toEqual({ "X-Demo-User": "a" });
  await session.signIn("r");
  expect(await session.headers()).toEqual({ "X-Demo-User": "r" });
  expect(demoPeople()).toEqual(PEOPLE);
});

function Draft() {
  return <output>{(useLocation().state as { draft?: string } | null)?.draft}</output>;
}

test("the bar changes who you are, and puts a line in the chat", async () => {
  const onBe = vi.fn(async () => {});
  const onExit = vi.fn(async () => {});
  render(
    <MemoryRouter>
      <DemoBar people={PEOPLE} current="a" onBe={onBe} onExit={onExit} />
      <Draft />
    </MemoryRouter>,
  );
  await userEvent.click(screen.getByRole("button", { name: "What to try" }));
  await userEvent.click(screen.getByRole("button", { name: /Dadi se kal shaam/ }));
  expect(screen.getByRole("status").textContent).toBe("Dadi se kal shaam baat karni hai");
  await userEvent.click(screen.getByRole("button", { name: "Riya" }));
  expect(onBe).toHaveBeenLastCalledWith("r");
  await userEvent.click(screen.getByRole("button", { name: "Start again" }));
  expect(onBe).toHaveBeenLastCalledWith(undefined);
  await userEvent.click(screen.getByRole("button", { name: "Exit demo" }));
  expect(onExit).toHaveBeenCalledOnce();
});

test("signing out of the demo leaves it, for the page with Google", async () => {
  const left = vi.spyOn(visit, "leaveDemo").mockImplementation(() => {});
  const me = { user_id: "a", suggested_name: "Aarav", account: null };
  vi.stubGlobal(
    "fetch",
    vi.fn(async (path: string) =>
      Response.json(path.endsWith("/login") ? VISIT : path.endsWith("/visit") ? { people: PEOPLE } : me),
    ),
  );
  const { result } = renderHook(() => useAccount());
  await waitFor(() => expect(result.current.step).toBe("signedIn"));
  await act(() => (result.current as SignedIn).signOut());
  expect(left).toHaveBeenCalledOnce();
  expect(demoPeople()).toEqual([]);
});

test("a visit that has ended still offers Google", () => {
  render(<SignInScreen isDemo isVisit hasFailed onSignIn={async () => {}} />);
  const google = screen.getByRole("link", { name: "Continue with Google" });
  expect(google.getAttribute("href")).toBe("/#sign-in");
});

test("the first page offers the demo only where there is one", async () => {
  const props = { isDemo: false, hasFailed: false, onSignIn: async () => {} };
  const { rerender } = render(<SignInScreen {...props} />);
  expect(screen.queryByRole("link", { name: /Try the demo/ })).toBeNull();
  rerender(<SignInScreen {...props} hasVisitorDemo />);
  expect(screen.getByRole("link", { name: /Try the demo/ }).getAttribute("href")).toBe("/demo/");
});
