import { cleanup, screen, within } from "@testing-library/react";
import { expect, test } from "vitest";
import { allComparables, site } from "../data";
import live from "../generated/site.json";
import type { SiteData } from "../types";
import { open } from "./helpers";

// The other tests read a fixed copy of the data. This one opens every page with today's.
const today = live as unknown as SiteData;
Object.assign(site, today);
allComparables.splice(0, allComparables.length, ...today.seeds, ...today.compare_peers);

test("lists every recent seed in today's data and opens each one's page", () => {
  open("#/");
  const list = screen.getByRole("list", { name: "Recent New Zealand seeds" });
  expect(within(list).getAllByRole("listitem")).toHaveLength(today.seeds.length);
  for (const seed of today.seeds) {
    cleanup();
    open(`#/venture/${seed.id}`);
    expect(screen.getByRole("heading", { level: 1, name: seed.name })).toBeTruthy();
  }
});

test("compares any recent seed with any earlier startup in today's data", () => {
  for (const peer of today.compare_peers) {
    cleanup();
    open(`#/compare/${today.seeds[0]?.id}/${peer.id}`);
    expect(screen.getByRole("heading", { name: "Compare startups" })).toBeTruthy();
  }
});
