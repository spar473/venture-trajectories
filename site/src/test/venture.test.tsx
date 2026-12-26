import { screen } from "@testing-library/react";
import { expect, test } from "vitest";
import { expectNoAxeProblems, open } from "./helpers";

test("shows range, caution, caveats and six look-alikes for Contented", async () => {
  open("#/venture/contented");
  expect(screen.getByRole("heading", { name: "Contented" })).toBeTruthy();
  expect(screen.getAllByText(/5 to 20 in 100/).length).toBeGreaterThanOrEqual(1);
  expect(screen.getByText(/3 of 10 groups/)).toBeTruthy();
  expect(screen.getByText(/still without a Series A at this age/i)).toBeTruthy();
  expect(screen.getByText(/may also be lower for new seeds/i)).toBeTruthy();
  expect(screen.getByText(/chosen, not sampled/)).toBeTruthy();
  expect(screen.getByText(/examples, not odds/)).toBeTruthy();
  expect(screen.getByText(/37 of 85/)).toBeTruthy();
  expect(screen.getByText(/6 startups raised between half and double/)).toBeTruthy();
  expect(screen.getByText("Show chart as a table")).toBeTruthy();
  await expectNoAxeProblems();
});

test("holds back non-AI range for Exaba and flags fewer than five matches", () => {
  open("#/venture/exaba");
  expect(screen.getByText("No range: not an AI company")).toBeTruthy();
  expect(screen.getByText(/Fewer than five matches/)).toBeTruthy();
});

test("shows Drumbeat AI range resting on one source", () => {
  open("#/venture/drumbeat");
  expect(screen.getAllByText(/10 to 25 in 100/).length).toBeGreaterThanOrEqual(1);
  expect(screen.getByText(/rests on one source/)).toBeTruthy();
});

test("shows range and early-rounds-missing note for COUNT", () => {
  open("#/venture/count");
  expect(screen.getAllByText(/10 to 25 in 100/).length).toBeGreaterThanOrEqual(1);
  expect(screen.getByText(/Earlier round amounts aren't known for COUNT/)).toBeTruthy();
});

test("shows zero look-alikes note for Marloo", () => {
  open("#/venture/marloo");
  expect(screen.getAllByText(/5 to 20 in 100/).length).toBeGreaterThanOrEqual(1);
  expect(screen.getByText(/Too few to show a pattern/)).toBeTruthy();
});
