/**
 * Writes docs/translation-check.md from the language files, so the sheet can't drift from what
 * the page shows. Run `npm run translation-sheet` again after changing any guest line.
 * It overwrites the file, so people mark a copy of it.
 */
import { writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { runnerImport } from "vite";

const path = (relative) => fileURLToPath(new URL(relative, import.meta.url));
const load = async (file) => (await runnerImport(path(`../src/voice/${file}`))).module;

const CODES = ["bn", "gu", "kn", "ml", "mr", "od", "pa", "ta", "te"];
// What she is asked to agree to. A wrong word matters most here.
const CONSENT = ["askTitle", "askWho", "askSarvam", "askDelete", "agree", "disagree"];
// The names of languages sit in the same files, but are keyed by code and shown in one place.
const SKIPPED = ["locale"];

const { en } = await load("words/en.ts");
const when = await load("when.ts");

/** A line with its blanks named, so a checker sees where the person's name goes. */
function show(value) {
  if (typeof value !== "function") return value;
  const names = /^\(?([^)=]*)\)?\s*=>/.exec(value.toString())[1];
  return value(...names.split(",").map((name) => `{${name.trim().split(":")[0]}}`));
}

const cell = (text) => String(text).replaceAll("|", "\\|");

function rows(english, draft) {
  return Object.keys(draft).flatMap((section) => {
    if (SKIPPED.includes(section)) return [];
    return Object.entries(draft[section]).map(([key, value]) => {
      const mark = section === "guest" && CONSENT.includes(key) ? " **(consent)**" : "";
      const line = `\`${section}.${key}\`${mark}`;
      return `| ${line} | ${cell(show(english[section][key]))} | ${cell(show(value))} | |`;
    });
  });
}

const SAMPLES = ["2026-12-27T03:00:00Z", "2026-12-28T07:00:00Z", "2027-01-01T13:30:00Z"];

async function section(code) {
  const { guest } = await load(`words/guest/${code}.ts`);
  const { words, isChecked } = guest;
  return [
    `## ${en.languageNames[`${code}-IN`]} (\`${code}.ts\`)`,
    "",
    isChecked ? "Checked, and shown to people." : "Not checked yet, so people read English.",
    "",
    "| Line | English | Draft | OK or better words |",
    "|---|---|---|---|",
    ...rows(en, words),
    "",
    "Dates and times come from the phone, and may differ a little between phones. In India time:",
    "",
    "| English | On the page | OK? |",
    "|---|---|---|",
    ...SAMPLES.map(
      (start) => `| ${when.whenOf(start, "en-IN")} | ${when.whenOf(start, words.locale)} | |`,
    ),
    "",
  ].join("\n");
}

process.env.TZ = "Asia/Kolkata";

const HEADER = `# Checking the guest page's words

These are drafts written by an AI. No native speaker has checked them, so people still read English.
This file is made by \`cd frontend && npm run translation-sheet\`. Mark a copy, as it is overwritten.

1. Find two people who read English and the language well. Each goes through its table alone.
2. In the last column write OK, or better words. Keep \`{name}\`, \`{language}\`, \`{minutes}\` and \`{place}\`.
3. Use the respectful "you", as to a grandparent, and words that are said at home.
4. Read the **(consent)** lines twice: she agrees to a recording on the strength of them.
5. When both agree, put the changes in \`frontend/src/voice/words/guest/<code>.ts\`, change
   \`isChecked: false\` to \`true\`, and make this sheet again.
`;

const sections = [];
for (const code of CODES) sections.push(await section(code));
writeFileSync(path("../../docs/translation-check.md"), `${HEADER}\n${sections.join("\n")}`);
console.log(`docs/translation-check.md: ${CODES.length} languages`);
