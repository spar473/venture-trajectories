import { site } from "../data";
import { TrialChart } from "../parts/TrialChart";
import { links } from "../route";

const METHOD_DOCS_URL = "https://github.com/spar473/venture-trajectories/blob/main/docs/METHOD.md";

export function Method() {
  const { winner_label, cb_n, ai_n } = site.method;

  return (
    <>
      <h1 tabIndex={-1}>How it works</h1>
      <p className="lead">This site answers two separate questions, and the two sides never mix.</p>

      <div className="flow-box" aria-label="Two separate data paths">
        <div className="flow-card">
          <h2 style={{ fontSize: 16, marginBottom: 6 }}>Outside funding files</h2>
          <p className="s m" style={{ margin: 0 }}>
            Counts from {site.dataset_years} AI funding rounds set the percentage ranges.
          </p>
        </div>
        <div className="flow-sep" aria-hidden="true">
          kept apart
        </div>
        <div className="flow-card">
          <h2 style={{ fontSize: 16, marginBottom: 6 }}>
            <a href="https://github.com/spar473/venture-histories">Venture Histories</a>
          </h2>
          <p className="s m" style={{ margin: 0 }}>
            Real startups from commit {site.vh_commit} provide the named examples, and names never become
            percentages.
          </p>
        </div>
      </div>

      <section aria-labelledby="test-heading">
        <h2 id="test-heading">Method test</h2>
        <p className="s m">
          We tested six methods on {cb_n.toLocaleString()} Crunchbase seeds from 2010 to 2011 and {ai_n} AI
          seeds from 2023 to 2024.
        </p>
        <TrialChart />
        <p style={{ marginTop: 12 }}>
          No method passed our 85% range honesty check (plain average hit 3 of 10 groups), so{" "}
          <b>{winner_label}</b> is the fallback; see the <a href={METHOD_DOCS_URL}>method notes</a> for likely
          causes.
        </p>
        <p className="s m">
          Seed size still carries information. Both the month-by-month model and our own model beat the plain
          average in all 12 combinations of file, outcome, and age, with the whole 90% range above zero.
          Because those 12 overlap and AI raises are few, this is a strong hint, not proof.
        </p>
      </section>

      <section aria-labelledby="limits-heading">
        <h2 id="limits-heading">What this site can't know</h2>
        <ul>
          <li>Series A rounds and private deals that never reach public news.</li>
          <li>Product quality, customers, revenue, burn rate, or team strength.</li>
          <li>Whether one specific startup will raise next, close, or stay private.</li>
        </ul>
        <p className="s m">
          Credit: {site.dataset_credit}, plus Crunchbase 2013. The <a href={links.record}>Track record</a> is
          a public, dated log; a clean test needs seeds after June 2026 in a newer file.
        </p>
      </section>
    </>
  );
}
