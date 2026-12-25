import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, test } from "vitest";
import { expectNoAxeProblems, open } from "./helpers";

test("compares Contented and Marloo, flags overlap, and switches age", async () => {
  open("#/compare/contented/marloo");
  expect(screen.getByRole("heading", { name: "Compare startups" })).toBeTruthy();
  expect(screen.getByText(/too close to tell apart/i)).toBeTruthy();
  expect(screen.queryByText(/\bwinner\b/i)).toBeNull();
  expect(screen.queryByText(/\bbest\b/i)).toBeNull();

  await userEvent.click(screen.getByRole("button", { name: "12 months" }));
  expect(screen.getAllByText(/Not reached yet/)).toHaveLength(2);

  await userEvent.selectOptions(screen.getByLabelText("Third venture (optional)"), "heidi");
  expect(location.hash).toBe("#/compare/contented/marloo/heidi");
  expect(screen.getByText(/Older venture\. See Heidi on Venture Histories\./)).toBeTruthy();

  await expectNoAxeProblems();
});
