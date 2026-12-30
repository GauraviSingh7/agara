import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, expect, test, vi } from "vitest";
import { App } from "../src/App";
import { SetupScreen } from "../src/features/auth/SetupScreen";
import { json } from "./media";

/** Stands in for Supabase: whether Google's sign-in is still good on this browser. */
const google = vi.hoisted(() => ({ session: null as object | null, signOut: vi.fn(), signIn: vi.fn() }));
vi.mock("@supabase/supabase-js", () => ({
  isAuthRetryableFetchError: () => false,
  createClient: () => ({
    auth: {
      initialize: async () => ({ error: null }),
      getSession: async () => ({ data: { session: google.session }, error: null }),
      signOut: google.signOut,
      signInWithOAuth: google.signIn,
      onAuthStateChange: () => ({ data: { subscription: { unsubscribe: () => {} } } }),
    },
  }),
}));

const ME = {
  user_id: "00000000-0000-4000-8000-000000000001",
  suggested_name: "Om",
  account: {
    name: "Om",
    agent_name: "Mitra",
    language: "en-IN",
    gender: null,
    phone: null,
    time_zone: "Asia/Kolkata",
    quiet_from: "22:00:00",
    quiet_until: "08:00:00",
  },
};

beforeEach(() => {
  localStorage.clear();
  sessionStorage.clear();
  google.session = { access_token: "token", user: { id: ME.user_id } };
  google.signOut.mockReset().mockImplementation(async () => {
    google.session = null;
    return { error: null };
  });
  google.signIn.mockReset().mockResolvedValue({ error: null });
  vi.stubGlobal(
    "fetch",
    vi.fn(async (path: string) => {
      if (path === "/v1/login") return json({ is_demo: false, supabase_url: "https://x.example", supabase_key: "k" });
      if (path === "/v1/me") return json(ME);
      if (path === "/v1/calendar") return json({ is_available: false, is_connected: false, email: null });
      return json([]);
    }),
  );
});

const open = () =>
  render(
    <MemoryRouter initialEntries={["/settings"]}>
      <App />
    </MemoryRouter>,
  );

const signOut = async (how: RegExp) => {
  await userEvent.click(await screen.findByRole("button", { name: "Sign out" }));
  await userEvent.click(screen.getByRole("button", { name: how }));
};

test("remembered: Begin lets them back in without Google, also after a reload", async () => {
  const { unmount } = open();
  await signOut(/^Remember me/);
  await screen.findByRole("button", { name: /Begin/ });
  expect(google.signOut).not.toHaveBeenCalled();
  unmount();

  open();
  await userEvent.click(await screen.findByRole("button", { name: /Begin/ }));
  // Home, and not back in the settings.
  expect(await screen.findByRole("heading", { name: "Mitra" })).toBeTruthy();
  expect(google.signIn).not.toHaveBeenCalled();
});

test("not remembered: signed out for real, and only Google is offered", async () => {
  open();
  await signOut(/^Don't remember me/);
  expect(await screen.findByRole("button", { name: "Continue with Google" })).toBeTruthy();
  expect(screen.queryByRole("button", { name: /Begin/ })).toBeNull();
  expect(google.signOut).toHaveBeenCalledOnce();
});

test("signing in as someone else first forgets who was remembered", async () => {
  open();
  await signOut(/^Remember me/);
  await userEvent.click(await screen.findByRole("button", { name: "Continue with Google" }));
  await waitFor(() => expect(google.signIn).toHaveBeenCalledOnce());
  expect(google.signOut).toHaveBeenCalledOnce();
  expect(localStorage.length).toBe(0);
});

test("a sign-in that ran out meanwhile asks for Google again", async () => {
  open();
  await signOut(/^Remember me/);
  google.session = null;
  await userEvent.click(await screen.findByRole("button", { name: /Begin/ }));
  await waitFor(() => expect(screen.queryByRole("button", { name: /Begin/ })).toBeNull());
  expect(screen.getByRole("button", { name: "Continue with Google" })).toBeTruthy();
  expect(localStorage.length).toBe(0);
});

test("in the demo, settings say Exit demo and ask nothing", async () => {
  const onSignOut = vi.fn(async () => {});
  render(
    <MemoryRouter>
      <SetupScreen me={ME} onSave={async () => {}} onSignOut={onSignOut} isDemoVisit />
    </MemoryRouter>,
  );
  expect(screen.queryByRole("button", { name: "Sign out" })).toBeNull();
  await userEvent.click(screen.getByRole("button", { name: "Exit demo" }));
  expect(onSignOut).toHaveBeenCalledOnce();
});

test("the choice closes with Escape or a tap elsewhere, and nobody is signed out", async () => {
  open();
  const button = await screen.findByRole("button", { name: "Sign out" });
  const choice = () => screen.queryByRole("group", { name: "Sign out" });
  await userEvent.click(button);
  expect(choice()).toBeTruthy();
  await userEvent.keyboard("{Escape}");
  expect(choice()).toBeNull();
  await userEvent.click(button);
  await userEvent.click(screen.getByRole("heading", { name: "Settings" }));
  expect(choice()).toBeNull();
  expect(google.signOut).not.toHaveBeenCalled();
});
