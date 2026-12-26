import { fireEvent, screen } from "@testing-library/react";
import { expect, test } from "vitest";
import { allComparables, site } from "../data";
import { expectNoAxeProblems, open } from "./helpers";

test("updates range with age slider only and contains zero company names", async () => {
  open("#/range");
  expect(screen.getByRole("heading", { name: "Explore the AI range" })).toBeTruthy();
  expect(screen.queryByLabelText(/Seed size/i)).toBeNull();
  expect(screen.getAllByText(/10 to 25 in 100/).length).toBeGreaterThanOrEqual(1);
  expect(screen.getByText(/still without a Series A at this age/i)).toBeTruthy();
  expect(screen.getByText(/may also be lower for new seeds/i)).toBeTruthy();

  const ageSlider = screen.getByLabelText(/Months since seed:/);
  fireEvent.change(ageSlider, { target: { value: "18" } });
  expect(screen.getAllByText(/up to 10 in 100/).length).toBeGreaterThanOrEqual(1);

  const text = (document.querySelector("main")?.textContent ?? "").toLowerCase();
  for (const v of allComparables) {
    expect(text).not.toContain(v.name.toLowerCase());
  }
  for (const p of site.past_seeds) {
    expect(text).not.toContain(p.name.toLowerCase());
  }

  await expectNoAxeProblems();
});
