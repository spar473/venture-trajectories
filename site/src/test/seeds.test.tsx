import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, test } from "vitest";
import { expectNoAxeProblems, open } from "./helpers";

test("lists eight recent seeds newest first, filters cleanly, and links past seeds", async () => {
  open("#/");
  const list = () => within(screen.getByRole("list", { name: "Recent New Zealand seeds" }));
  const rows = list().getAllByRole("listitem");
  expect(rows).toHaveLength(8);
  expect(rows[0]?.textContent).toContain("COUNT");
  expect(rows[0]?.textContent).toContain("Early rounds missing");
  expect(rows[7]?.textContent).toContain("Contented");
  expect(screen.queryByRole("button", { name: /sort/i })).toBeNull();
  expect(screen.getByText("Captivate Technology")).toBeTruthy();
  expect(screen.getByText("HeartLab")).toBeTruthy();
  expect(screen.getByText("Upstock")).toBeTruthy();

  await userEvent.type(screen.getByLabelText("Search startups"), "marloo");
  expect(list().getAllByRole("listitem")).toHaveLength(1);
  expect(list().getAllByRole("listitem")[0]?.textContent).toContain("Marloo");

  await userEvent.click(screen.getByRole("button", { name: "Clear" }));
  expect(list().getAllByRole("listitem")).toHaveLength(8);

  await expectNoAxeProblems();
});
