import { useSyncExternalStore } from "react";

// Every page and comparison lives after #, so links work on GitHub Pages without server rules.
export type Route =
  | { page: "seeds" }
  | { page: "venture"; id: string }
  | { page: "compare"; ids: string[] }
  | { page: "range" }
  | { page: "record" }
  | { page: "method" }
  | { page: "missing" };

function decode(part: string): string {
  try {
    return decodeURIComponent(part);
  } catch {
    return part;
  }
}

export function readRoute(hash: string): Route {
  const [page = "", ...rest] = hash.replace(/^#\/?/, "").split("/").filter(Boolean).map(decode);
  if (page === "") return { page: "seeds" };
  if (page === "venture" && rest.length === 1) return { page: "venture", id: rest[0]! };
  if (page === "compare") return { page: "compare", ids: rest };
  if (page === "range" && rest.length === 0) return { page: "range" };
  if (page === "record" && rest.length === 0) return { page: "record" };
  if (page === "method" && rest.length === 0) return { page: "method" };
  return { page: "missing" };
}

export const links = {
  seeds: "#/",
  venture: (id: string) => `#/venture/${id}`,
  compare: (ids: string[]) => ["#/compare", ...ids].join("/"),
  range: "#/range",
  record: "#/record",
  method: "#/method",
};

const CHANGED = "route-replaced";

/** Changes the link without adding a step to the Back button. */
export function replaceRoute(hash: string) {
  history.replaceState(null, "", hash);
  dispatchEvent(new Event(CHANGED));
}

function subscribe(tell: () => void) {
  addEventListener("hashchange", tell);
  addEventListener(CHANGED, tell);
  return () => {
    removeEventListener("hashchange", tell);
    removeEventListener(CHANGED, tell);
  };
}

export const useHash = () => useSyncExternalStore(subscribe, () => location.hash);
