import { expect, test } from "vitest";
import { links, readRoute } from "../route";

test("reads every page route and rejects unknown paths", () => {
  expect(readRoute("")).toEqual({ page: "seeds" });
  expect(readRoute("#/")).toEqual({ page: "seeds" });
  expect(readRoute(links.venture("contented"))).toEqual({ page: "venture", id: "contented" });
  expect(readRoute(links.compare(["contented", "marloo"]))).toEqual({
    page: "compare",
    ids: ["contented", "marloo"],
  });
  expect(readRoute(links.range)).toEqual({ page: "range" });
  expect(readRoute(links.record)).toEqual({ page: "record" });
  expect(readRoute(links.method)).toEqual({ page: "method" });
  expect(readRoute("#/unknown")).toEqual({ page: "missing" });
  expect(readRoute("#/range/extra")).toEqual({ page: "missing" });
});
