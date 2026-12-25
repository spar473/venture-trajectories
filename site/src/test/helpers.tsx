import { act, render } from "@testing-library/react";
import axe from "axe-core";
import { expect } from "vitest";
import { App } from "../App";

export function open(hash: string) {
  history.replaceState(null, "", hash);
  return render(<App />);
}

export async function goTo(hash: string) {
  await act(async () => {
    history.replaceState(null, "", hash);
    dispatchEvent(new Event("hashchange"));
  });
}

/** Automatic accessibility rules. Contrast and layout need a real browser, checked in screens.mjs. */
export async function expectNoAxeProblems() {
  const result = await axe.run(document.body, { rules: { "color-contrast": { enabled: false } } });
  expect(result.violations.map((v) => `${v.id}: ${v.nodes[0]?.html}`)).toEqual([]);
}
