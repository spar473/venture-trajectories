import { useSyncExternalStore } from "react";

const QUERY = "(max-width: 760px)";

function subscribe(tell: () => void) {
  const query = window.matchMedia?.(QUERY);
  query?.addEventListener("change", tell);
  return () => query?.removeEventListener("change", tell);
}

export const useNarrow = () => useSyncExternalStore(subscribe, () => window.matchMedia?.(QUERY).matches ?? false);
