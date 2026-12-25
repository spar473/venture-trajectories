import { expect, test } from "vitest";
import { allComparables, site } from "../data";
import { open } from "./helpers";

const WORD_LIMIT = 250;
const BANNED = [
  "leverage",
  "robust",
  "seamless",
  "comprehensive",
  "powerful",
  "cutting-edge",
  "state-of-the-art",
  "delve",
  "unlock",
  "empower",
  "insights",
  "journey",
  "ecosystem",
  "holistic",
  "best-in-class",
  "ai-powered",
  "game-changing",
];

const PAGES = [
  "#/",
  "#/venture/count",
  "#/venture/drumbeat",
  "#/venture/sterling",
  "#/venture/seascape",
  "#/venture/exaba",
  "#/venture/marloo",
  "#/venture/nextwork",
  "#/venture/contented",
  "#/compare/contented/marloo",
  "#/compare/contented/marloo/heidi",
  "#/range",
  "#/record",
  "#/method",
];

/** Authored prose words outside tables, company facts and data lists. */
function authoredWords(): string[] {
  const facts = (text: string) =>
    site.seeds.some(
      (s) =>
        text === s.what ||
        text.startsWith(`${s.industry}. ${s.place}.`) ||
        text.startsWith("AI product check:"),
    );
  return [...document.querySelectorAll("main h1, main h2, main h3, main summary, main p, main li, footer .w")]
    .filter((el) => !el.closest("table") && !el.closest(".peer-list") && !el.closest(".past-list"))
    .filter((el) => !facts(el.textContent?.trim() ?? ""))
    .flatMap((el) => (el.textContent ?? "").split(/\s+/).filter((w) => /\w/.test(w)));
}

test.each(PAGES)("keeps %s within word limit and plain wording rules", (hash) => {
  open(hash);
  const words = authoredWords();
  expect(words.length, `${hash} has ${words.length} authored words`).toBeLessThanOrEqual(WORD_LIMIT);

  const visible = document.querySelector("main")?.textContent ?? "";
  const footer = document.querySelector("footer")?.textContent ?? "";
  const all = `${visible}\n${footer}`;
  const low = all.toLowerCase();

  expect(footer).toContain("A study of past funding rounds. Not advice, and not a forecast for any company.");
  expect(document.querySelector(`footer a[href="${site.issues_url}"]`)?.textContent).toBe("Report a mistake");
  expect(all).not.toContain("\u2014");
  expect(all).not.toContain("!");
  expect(low).not.toContain("effective sample size");
  expect(low).not.toContain("clean check");
  expect(low).not.toMatch(/clean (test|check) is (the )?track record/);
  expect(low).not.toMatch(/\b(won|winning)\b/);
  expect(low).not.toMatch(/\bprediction(s)?\b/);
  for (const banned of BANNED) {
    expect(low).not.toMatch(new RegExp(`\\b${banned}\\b`));
  }

  if (hash === "#/range") {
    for (const v of allComparables) {
      expect(visible.toLowerCase()).not.toContain(v.name.toLowerCase());
    }
    for (const p of site.past_seeds) {
      expect(visible.toLowerCase()).not.toContain(p.name.toLowerCase());
    }
  }
});
