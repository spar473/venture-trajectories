import { useEffect, useRef } from "react";
import { seedById, site } from "./data";
import { Missing } from "./pages/Missing";
import { Tooltip } from "./parts/Tooltip";
import { links, readRoute, useHash } from "./route";
import { usePlace } from "./usePlace";

export function App() {
  const route = readRoute(useHash());
  const seed = route.page === "venture" ? seedById(route.id) : undefined;
  const page = route.page === "venture" && !seed ? "missing" : route.page;
  const main = useRef<HTMLElement>(null);

  const pageTitle =
    seed?.name ??
    {
      seeds: "",
      venture: "",
      compare: "Compare",
      range: "What moves the range",
      record: "Track record",
      method: "How it works",
      missing: "Page not found",
    }[page];

  useEffect(() => {
    document.title = pageTitle ? `${pageTitle} – Venture Trajectories` : "Venture Trajectories";
  }, [pageTitle]);

  usePlace(seed ? links.venture(seed.id) : page, main);

  const current = (name: string) => (page === name ? "page" : undefined);
  return (
    <>
      <a
        className="skip"
        href="#main"
        onClick={(e) => {
          e.preventDefault();
          main.current?.focus();
        }}
      >
        Skip to the content
      </a>
      <header>
        <div className="w">
          <a className="brand" href={links.seeds}>
            Venture Trajectories
          </a>
          <nav aria-label="Pages">
            <a href={links.seeds} aria-current={current("seeds") ?? (seed ? "true" : undefined)}>
              Seeds
            </a>
            <a href={links.compare([])} aria-current={current("compare")}>
              Compare
            </a>
            <a href={links.range} aria-current={current("range")}>
              Range
            </a>
            <a href={links.record} aria-current={current("record")}>
              Record
            </a>
            <a href={links.method} aria-current={current("method")}>
              Method
            </a>
          </nav>
          <span className="asof">Facts as of {site.facts_as_of}</span>
        </div>
      </header>
      <main className="w" id="main" ref={main} tabIndex={-1}>
        {page === "seeds" && (
          <>
            <h1 tabIndex={-1}>Recent New Zealand seeds</h1>
            <p className="lead">Compare young startups with past seeds at the same age.</p>
          </>
        )}
        {page === "missing" && <Missing />}
      </main>
      <footer>
        <div className="w">
          <span className="asof-phone">Facts as of {site.facts_as_of}. </span>
          A study of past funding rounds. Not advice, and not a forecast for any company.{" "}
          <a href={site.issues_url}>Report a mistake</a>.
        </div>
      </footer>
      <Tooltip />
    </>
  );
}
