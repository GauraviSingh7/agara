import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { BrowserRouter, MemoryRouter } from "react-router-dom";
import { beforeEach, expect, test, vi } from "vitest";
import { App } from "../src/App";
import type { LinkState } from "../src/features/linking/api";
import { Updates } from "../src/features/home/Updates";
import { LinkSection } from "../src/features/linking/LinkSection";
import { json } from "./media";

const ACCOUNT = {
  name: "Bina", agent_name: "Mitra", language: "en-IN", gender: null, phone: null,
  time_zone: "Asia/Kolkata", quiet_from: "22:00:00", quiet_until: "08:00:00",
};
const MASI = { id: "p1", nickname: "Asha masi", language: "hi-IN", gender: null, phone: null, has_whatsapp: true, rhythm: "weekly" };

let links: LinkState[];
let refusal: { status: number; detail: string } | null;
let sent: { method: string; path: string; body: unknown }[];

const state = (changes: Partial<LinkState>): LinkState => ({
  person_id: "p1", nickname: "Asha masi", state: "linked", answered_name: null, invite_id: null, ...changes,
});

beforeEach(() => {
  sessionStorage.clear();
  history.replaceState(null, "", "/");
  links = [];
  refusal = null;
  sent = [];
  vi.stubGlobal("fetch", async (path: string, init: RequestInit = {}) => {
    const method = init.method ?? "GET";
    if (path === "/v1/login") return json({ is_demo: true, supabase_url: "", supabase_key: "" });
    if (path === "/v1/me") return json({ user_id: "u2", suggested_name: "", account: ACCOUNT });
    if (path === "/v1/people") return json([MASI]);
    if (path === "/v1/links") return json(links);
    if (method === "GET") return json([]);
    sent.push({ method, path, body: init.body ? JSON.parse(String(init.body)) : null });
    if (refusal) return json({ detail: refusal.detail }, refusal.status);
    if (path === "/v1/links/look") return json({ name: "Asha" });
    if (path.endsWith("/invite")) {
      links = [state({ state: "invited" })];
      return json({ url: "https://agara.test/link#secret", whatsapp_url: "https://wa.me/?text=hi", expires_at: "" });
    }
    links = method === "DELETE" ? [] : [state({ state: "linked" })];
    return new Response(null, { status: 204 });
  });
});

const openInvite = () => {
  history.replaceState(null, "", "/link#secret");
  render(
    <BrowserRouter>
      <App />
    </BrowserRouter>,
  );
};

test("an invite is kept through signing in, and leaves the address at once", async () => {
  openInvite();
  expect(await screen.findByText(/Sign in to see who/)).toBeTruthy();
  expect(location.pathname + location.hash).toBe("/link");
  await userEvent.click(screen.getByRole("button", { name: /Riya/ }));
  expect(await screen.findByRole("heading", { name: "Asha would like to link with you" })).toBeTruthy();
  expect(sent).toEqual([{ method: "POST", path: "/v1/links/look", body: { token: "secret" } }]);
});

test("the one invited says who it is, and is told what comes next", async () => {
  sessionStorage.setItem("agara-demo-user", "u2");
  openInvite();
  const name = await screen.findByLabelText(/What do you call them/);
  expect(name).toHaveProperty("value", "Asha");
  await userEvent.selectOptions(screen.getByLabelText(/Who is Asha to you/), "Asha masi");
  await userEvent.click(screen.getByRole("button", { name: "Yes, link us" }));
  expect(await screen.findByText(/Asha now confirms that it is you/)).toBeTruthy();
  expect(sent.at(-1)?.body).toEqual({ token: "secret", person_id: "p1" });
  await userEvent.click(screen.getByRole("button", { name: "Go to home" }));
  expect(location.pathname).toBe("/");
  expect(sessionStorage.getItem("agara-invite")).toBeNull();
});

test("someone already linked is not offered, and a new person is added by name", async () => {
  sessionStorage.setItem("agara-demo-user", "u2");
  links = [state({ state: "linked" })];
  openInvite();
  const name = await screen.findByLabelText(/What do you call them/);
  expect(screen.queryByLabelText(/Who is Asha to you/)).toBeNull();
  await userEvent.clear(name);
  await userEvent.type(name, "Asha didi");
  await userEvent.click(screen.getByRole("button", { name: "Yes, link us" }));
  await waitFor(() => expect(sent.at(-1)?.body).toEqual({ token: "secret", nickname: "Asha didi" }));
});

test("not now links nothing, and does not ask again", async () => {
  sessionStorage.setItem("agara-demo-user", "u2");
  openInvite();
  await userEvent.click(await screen.findByRole("button", { name: "Not now" }));
  expect(sent.map((one) => one.path)).toEqual(["/v1/links/look"]);
  expect(sessionStorage.getItem("agara-invite")).toBeNull();
});

test("an invite that no longer works says so", async () => {
  sessionStorage.setItem("agara-demo-user", "u2");
  refusal = { status: 410, detail: "This invite doesn't work any more. Ask for a new one." };
  openInvite();
  expect((await screen.findByRole("alert")).textContent).toBe(refusal.detail);
  expect(screen.queryByRole("button", { name: "Yes, link us" })).toBeNull();
});

test("an invite is made and shared, then cancelled", async () => {
  render(<LinkSection personId="p1" name="Asha masi" />);
  await userEvent.click(await screen.findByRole("button", { name: "Invite Asha masi" }));
  const share = await screen.findByRole("link", { name: "Send on WhatsApp" });
  expect(share.getAttribute("href")).toBe("https://wa.me/?text=hi");
  await userEvent.click(screen.getByRole("button", { name: "Cancel the invite" }));
  expect(await screen.findByRole("button", { name: "Invite Asha masi" })).toBeTruthy();
  expect(sent.map((one) => one.method)).toEqual(["POST", "DELETE"]);
});

test("only the answer on the screen is confirmed", async () => {
  links = [state({ state: "answered", answered_name: "Asha K", invite_id: "i1" })];
  render(<LinkSection personId="p1" name="Asha masi" />);
  expect(await screen.findByText("Asha K answered your invite.")).toBeTruthy();
  await userEvent.click(screen.getByRole("button", { name: "Yes, link us" }));
  expect(await screen.findByText(/You and Asha masi are linked/)).toBeTruthy();
  expect(sent).toEqual([{ method: "POST", path: "/v1/people/p1/link", body: { invite_id: "i1" } }]);
});

test("unlinking needs a second yes", async () => {
  links = [state({ state: "linked" })];
  render(<LinkSection personId="p1" name="Asha masi" />);
  await userEvent.click(await screen.findByRole("button", { name: "Unlink" }));
  expect(sent).toEqual([]);
  expect(screen.getByText(/Calls and questions between you two are cancelled/)).toBeTruthy();
  await userEvent.click(screen.getByRole("button", { name: "Yes, unlink" }));
  expect(await screen.findByRole("button", { name: "Invite Asha masi" })).toBeTruthy();
});

test("home says who answered, and nothing about the rest", async () => {
  links = [state({ state: "answered", answered_name: "Asha K", invite_id: "i1" }), state({ person_id: "p2", state: "waiting" })];
  render(
    <MemoryRouter>
      <Updates updates={[]} reminders={[]} onCall={() => {}} onChanged={async () => {}} />
    </MemoryRouter>,
  );
  expect((await screen.findByRole("link", { name: "See who it is" })).getAttribute("href")).toBe("/people/p1");
  // Only the answered one is a row: the invite still waiting is not shown.
  expect(screen.getAllByRole("link", { name: "See who it is" })).toHaveLength(1);
  expect(screen.getByText("Asha K answered your invite.")).toBeTruthy();
});
