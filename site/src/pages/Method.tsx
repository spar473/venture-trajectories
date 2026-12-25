import { site } from "../data";
import { TrialChart } from "../parts/TrialChart";
import { links } from "../route";

export function Method() {
  const { winner_label, cb_n, cb_raises, ai_n, ai_raises } = site.method;

  return (
    <>
      <h1 tabIndex={-1}>How it works</h1>
      <p className="lead">Group percentages stay separate from named companies.</p>

      <div className="flow-box" aria-label="Two separate data paths">
        <div className="flow-card">
          <h2 style={{ fontSize: 16, marginBottom: 6 }}>Outside funding files</h2>
          <p className="s m" style={{ margin: 0 }}>
            Six methods tested forward. Builds AI ranges ({site.dataset_years}), counts only.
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
            Snapshot {site.vh_commit}. Half-to-double matches by age. Names never become rates.
          </p>
        </div>
      </div>

      <section aria-labelledby="test-heading">
        <h2 id="test-heading">Method test</h2>
        <p className="s m">
          Crunchbase 2010 to 2011 ({cb_n.toLocaleString()} seeds, {cb_raises} raises); AI 2023 to 2024 ({ai_n}{" "}
          seeds, {ai_raises} raises, too few alone).
        </p>
        <TrialChart />
        <p style={{ marginTop: 12 }}>
          No method passed 85% (plain average hit 3 of 10), so <b>{winner_label}</b> is the fallback. Likely
          causes: rates fell after 2007, early Crunchbase may hold more successes added later, and (for
          average) ignoring size while the check groups by size.
        </p>
        <p className="s m">
          Seed size carries information: month-by-month and our own model beat average in all 12 combinations
          of file, outcome, and age, whole 90% range above zero. The 12 overlap and AI has too few raises: a
          strong hint, not proof.
        </p>
      </section>

      <section aria-labelledby="limits-heading">
        <h2 id="limits-heading">Limits</h2>
        <ul>
          <li>Unannounced rounds or private deals.</li>
          <li>Product, customers, revenue, burn, or team.</li>
          <li>Which startup raises next or closes.</li>
        </ul>
        <p className="s m">
          {site.dataset_credit}, and Crunchbase 2013. <a href={links.record}>Track record</a> is a public,
          dated log; the real clean test uses a newer file with seeds after June 2026 once two years old.
        </p>
      </section>
    </>
  );
}
