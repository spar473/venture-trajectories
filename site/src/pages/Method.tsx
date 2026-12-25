import { site } from "../data";
import { TrialChart } from "../parts/TrialChart";
import { links } from "../route";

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
            Six methods tested forward in time. Builds AI ranges from {site.dataset_years} rounds. Counts
            only, no company names.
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
            Fixed snapshot ({site.vh_commit}). Matches startups that raised half to double by the same age.
            Names never become a percentage.
          </p>
        </div>
      </div>

      <section aria-labelledby="test-heading">
        <h2 id="test-heading">Method test results</h2>
        <p className="s m">
          Trained on 2005 to 2009 Crunchbase seeds and scored on 2010 to 2011 ({cb_n.toLocaleString()} seeds,{" "}
          {cb_raises} raises). AI 2023 to 2024 had {ai_n} seeds ({ai_raises} raises, too few to judge alone).
        </p>
        <TrialChart />
        <p style={{ marginTop: 12 }}>
          Five methods had lower error than plain average (four by over 2%), with 90% bootstrap whiskers.
          Ranges hit counts how many of 10 year-by-size groups landed inside their widened 90% range (mark:
          85%). All missed as rates fell after 2007, so we use <b>{winner_label}</b>.
        </p>
      </section>

      <section aria-labelledby="limits-heading">
        <h2 id="limits-heading">What this site can't know</h2>
        <ul>
          <li>Unannounced Series A rounds or private deals missing from news.</li>
          <li>Product quality, customers, revenue, burn rate, or team strength.</li>
          <li>Whether one startup inside a group will raise next, close, or stay private.</li>
        </ul>
        <p className="s m">
          Credit: {site.dataset_credit}, plus Crunchbase 2013. Both files were seen before this test; the
          clean check is the <a href={links.record}>Track record</a>.
        </p>
      </section>
    </>
  );
}
