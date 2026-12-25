import { screen } from "@testing-library/react";
import { expect, test } from "vitest";
import { expectNoAxeProblems, open } from "./helpers";

test("record page states nothing can be checked yet and lists all four entries", async () => {
  open("#/record");
  expect(screen.getByRole("heading", { name: "Track record" })).toBeTruthy();
  expect(screen.getByText("Nothing can be checked yet.")).toBeTruthy();
  expect(screen.getByText("Contented")).toBeTruthy();
  expect(screen.getByText("Sterling")).toBeTruthy();
  expect(screen.getByText("COUNT")).toBeTruthy();
  expect(screen.getByText("Marloo")).toBeTruthy();
  await expectNoAxeProblems();
});

test("method page shows two separate sides and all six methods including losers", async () => {
  open("#/method");
  expect(screen.getByRole("heading", { name: "How it works" })).toBeTruthy();
  expect(screen.getByText("Outside funding files")).toBeTruthy();
  expect(screen.getByText("Venture Histories", { selector: "h2" })).toBeTruthy();
  for (const label of [
    "Plain average",
    "Size band (half to double)",
    "Weighted by size rank",
    "Month-by-month logistic",
    "Flow model (exact rates)",
    "Flow with size and market",
  ]) {
    expect(screen.getAllByText(label).length).toBeGreaterThanOrEqual(1);
  }
  await expectNoAxeProblems();
});
