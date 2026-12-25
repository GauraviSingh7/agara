import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, expect, test, vi } from "vitest";
import { Home } from "../src/features/home/Home";
import { WordsProvider, wordsFor } from "../src/voice/words";
import { json } from "./media";

beforeEach(() => {
  vi.stubGlobal("fetch", async (path: string) => {
    if (path === "/v1/people") {
      return json([
        { id: "p1", nickname: "Riya", language: "en-IN" },
        { id: "p2", nickname: "Dadi", language: "hi-IN" },
        { id: "p3", nickname: "Nana", language: "en-IN" },
      ]);
    }
    return json([]);
  });
});

function open() {
  render(
    <MemoryRouter>
      <WordsProvider value={wordsFor("en")}>
        <Home name="Om" agentName="Mitra" />
      </WordsProvider>
    </MemoryRouter>,
  );
}

test("greets you, and shows the people your agent knows", async () => {
  open();
  expect(await screen.findByRole("heading", { name: "Who would you like to talk to?" })).toBeTruthy();
  const people = within(screen.getByRole("radiogroup", { name: "Your people" }));
  expect(people.getAllByRole("radio").map((tag) => tag.textContent)).toEqual(["Riya", "Dadi", "Nana"]);
});

test("choosing someone puts them in focus, and scheduling asks the agent in the chat", async () => {
  open();
  await userEvent.click(await screen.findByRole("radio", { name: "Riya" }));
  expect(screen.getByRole("radio", { name: "Riya" }).getAttribute("aria-checked")).toBe("true");

  await userEvent.click(screen.getByRole("button", { name: "Schedule a call" }));
  const box = screen.getByLabelText("Your message") as HTMLInputElement;
  expect(box.value).toBe("I want to talk to Riya this week");
  expect(document.activeElement).toBe(box);
});

test("the arrow keys move along the people", async () => {
  open();
  const first = await screen.findByRole("radio", { name: "Riya" });
  first.focus();
  await userEvent.click(first);
  await userEvent.keyboard("{ArrowDown}");
  expect(screen.getByRole("radio", { name: "Dadi" }).getAttribute("aria-checked")).toBe("true");
});

test("the covers can be filtered, and a suggestion starts a call with who made it", async () => {
  open();
  await screen.findByRole("heading", { name: "Something to talk about" });
  await userEvent.click(screen.getByRole("tab", { name: "Books" }));
  expect(screen.getAllByRole("button", { name: /^The Guide/ })).toHaveLength(1);
  expect(screen.queryByRole("button", { name: /^The Lunchbox/ })).toBeNull();
  expect(screen.getAllByRole("tab").filter((tab) => tab.getAttribute("aria-selected") === "true")).toHaveLength(1);

  await userEvent.click(screen.getByRole("button", { name: /^Schedule a call with/ }));
  expect((screen.getByLabelText("Your message") as HTMLInputElement).value).toMatch(
    /^I want to talk to \w+ this week$/,
  );
});

test("a reminder can be ticked off, and a suggestion added to the list", async () => {
  open();
  const reminders = await screen.findByRole("heading", { name: "Reminders" });
  const section = reminders.closest("section") as HTMLElement;
  expect(within(section).getByRole("status").textContent).toBe("3 reminders are waiting.");
  await userEvent.click(within(section).getAllByRole("checkbox")[0] as HTMLElement);
  expect(within(section).getByRole("status").textContent).toBe("2 reminders are waiting.");

  await userEvent.click(screen.getByRole("button", { name: "Add this" }));
  expect(within(section).getAllByRole("checkbox")).toHaveLength(4);
});

test("opening a file shows its note", async () => {
  open();
  await userEvent.click(await screen.findByRole("button", { name: "Open Kabir" }));
  expect(screen.getByText("Note 2 / 8")).toBeTruthy();
  expect(screen.getByText(/Kabir played his first full taal/, { selector: ".sr-only" })).toBeTruthy();
});
