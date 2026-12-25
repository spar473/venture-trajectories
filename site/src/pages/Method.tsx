import { site } from "../data";
import { TrialChart } from "../parts/TrialChart";

export function Method() {
  const { winner_label, cb_n, cb_raises, ai_n, ai_raises } = site.method;

  return (
    <>
      <h1 tabIndex={-1}>How it works</h1>
      <p className="lead">
        Two separate sides keep group percentages apart from named companies.
      </p>

      <div className="flow-box" aria-label="Two separate data paths">
        <div className="flow-card">
          <h2 style={{ fontSize: 16, marginBottom: 6 }}>Outside funding files</h2>
          <p className="s m" style={{ margin: 0 }}>
            Six methods tested forward in time. The simplest passing one builds the ranges from{" "}
            {site.dataset_years} AI rounds. Counts only, no company names.
          </p>
        </div>
        <div className="flow-plus" aria-hidden="true">
          +
        </div>
        <div className="flow-card">
          <h2 style={{ fontSize: 16, marginBottom: 6 }}>Venture Histories</h2>
          <p className="s m" style={{ margin: 0 }}>
            Fixed snapshot at commit {site.vh_commit}. Finds real startups that raised half to double by the
            same seed age. Names never become a percentage.
          </p>
        </div>
      </div>

      <section aria-labelledby="test-heading">
        <h2 id="test-heading">Method test results</h2>
        <p className="s m">
          Crunchbase 2010 to 2011 had {cb_n.toLocaleString()} seeds ({cb_raises} raises). AI 2023 to 2024 had{" "}
          {ai_n} seeds ({ai_raises} raises, too few to judge alone).
        </p>
        <TrialChart />
        <p style={{ marginTop: 12 }}>
          Five methods had lower error than the plain average on Crunchbase (four by more than 2%), yet every
          method missed the range honesty mark because raising rates fell sharply between 2005 and 2011. So
          the site uses <b>{winner_label}</b>.
        </p>
      </section>

      <section aria-labelledby="limits-heading">
        <h2 id="limits-heading">What this site can't know</h2>
        <ul>
          <li>Unannounced Series A rounds, or private deals not in public news.</li>
          <li>Product quality, customers, revenue, burn rate, or team strength.</li>
          <li>Whether a startup inside a group will raise next, close, or stay private.</li>
        </ul>
        <p className="s m">
          Source credit: {site.dataset_credit}. Both past files were seen before this test; the clean check is
          the dated record.
        </p>
      </section>
    </>
  );
}
