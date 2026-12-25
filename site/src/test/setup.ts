import { cleanup } from "@testing-library/react";
import { afterEach, beforeEach, vi } from "vitest";

window.scrollTo = vi.fn();
Element.prototype.scrollIntoView = vi.fn();
beforeEach(() => history.replaceState(null, "", "#/"));
afterEach(cleanup);
