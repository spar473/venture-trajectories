import { fmtUsd, site } from "../data";
import { RangeBar } from "../parts/RangeBar";
import { type ChartSeries, TrajectoryChart } from "../parts/TrajectoryChart";
import { links } from "../route";
import type { LookAlikeItem, SeedEntry } from "../types";

const GROUP_LABELS: { key: keyof SeedEntry["look_alikes"]["groups"]; title: string }[] = [
  { key: "raised_series_a", title: "Raised a Series A within two years" },
  { key: "still_going", title: "Still going without one at two years" },
  { key: "closed_or_sold", title: "Closed or sold within two years" },
];

function PeerRow({ item, ageMonths }: { item: LookAlikeItem; ageMonths: number | null }) {
  const later = item.later.replace(/\.$/, "");
  const at24 = item.at_24m.replace(/\.$/, "");
  return (
    <li>
      <b>
        <a href={item.venture_histories_url}>{item.name}</a>
      </b>
      <span className="sub">
        {fmtUsd(item.raised_usd_m)} raised by {Math.round(ageMonths ?? 0)} months ({item.industry}).
      </span>
      <span className="sub">{at24}.</span>
      <span className="sub">{later.startsWith("Latest known") ? `${later}.` : `Later: ${later}.`}</span>
    </li>
  );
}

export function OneVenture({ seed }: { seed: SeedEntry }) {
  const lk = seed.look_alikes;
  const series: ChartSeries[] = [
    ...seed.peer_curves.map((p) => ({
      id: p.id,
      name: p.name,
      curve: p.curve,
      slot: -1,
      stopped: p.stopped,
      endMonths: p.end_months,
    })),
    { id: seed.id, name: seed.name, curve: seed.curve, slot: null },
  ];
  const caption = lk.eligible
    ? `Cumulative known money raised by ${seed.name} and ${lk.total} look-alike startups by months since Seed.`
    : `Cumulative known money raised by ${seed.name} by months since Seed (early rounds missing).`;

  return (
    <>
      <h1 tabIndex={-1}>{seed.name}</h1>
      <p className="lead">{seed.what}</p>
      <p className="s m">
        {seed.industry}. {seed.place}. Seeded {seed.seed_date_words} ({seed.seed_size_text},{" "}
        {seed.age_words} ago).
      </p>

      <div className="two">
        <TrajectoryChart series={series} caption={caption} legend="venture" />

        <aside className="panel" aria-labelledby="range-heading">
          <h2 id="range-heading">AI Series A range (2 years)</h2>
          <RangeBar range={seed.range} showTicks />
          {seed.range.shown && (
            <>
              <p style={{ marginTop: 12 }}>{seed.range.text}</p>
              <p className="s m">
                Only includes seeds still without a Series A at this age. From {site.dataset_years} outside
                AI funding rounds ({site.method_label}).
              </p>
              <p className="s m">
                This kind of range held the real rate for only 3 of 10 groups in the 2010 to 2011 test, so
                treat it as rough. It also ignores seed size.
              </p>
              <p className="caution">{site.caution}</p>
            </>
          )}
          <p className="s m" style={{ marginTop: 12 }}>
            AI product check: {seed.ai_reason}{" "}
            {seed.ai_source_url && <a href={seed.ai_source_url}>Source</a>}
          </p>
          <a className="button" href={links.compare([seed.id, seed.id === "marloo" ? "contented" : "marloo"])}>
            Compare
          </a>
          <a className="button" href={seed.venture_histories_url}>
            Venture Histories ↗
          </a>
        </aside>
      </div>

      <section aria-labelledby="peers-heading">
        <h2 id="peers-heading">Look-alikes from Venture Histories</h2>
        <p className="s m">
          Venture Histories' {site.startup_count} startups were chosen, not sampled, and include many well-known
          successes. These are examples, not odds.
        </p>
        {!lk.eligible ? (
          <p className="m">
            Earlier round amounts aren't known for {seed.name}, so it gets no look-alikes and does not count
            as one.
          </p>
        ) : lk.total === 0 ? (
          <p className="m">
            No Venture Histories startup raised between half and double this amount by {seed.age_words}. Too
            few to show a pattern.
          </p>
        ) : (
          <>
            <p className="s m">
              {lk.total} startup{lk.total === 1 ? "" : "s"} raised between half and double{" "}
              {fmtUsd(lk.own_usd_m ?? 0)} by {seed.age_words}. Closest amount first within each outcome group.
              {lk.total < 5 && " Fewer than five matches, so too few to show a pattern."}
            </p>
            <div className="peer-groups">
              {GROUP_LABELS.map(({ key, title }) => {
                const items = lk.groups[key];
                return (
                  <div key={key}>
                    <h3>
                      {title} ({items.length})
                    </h3>
                    {items.length === 0 ? (
                      <p className="s m">None.</p>
                    ) : (
                      <ul className="plain peer-list">
                        {items.map((item) => (
                          <PeerRow key={item.id} item={item} ageMonths={lk.age_months} />
                        ))}
                      </ul>
                    )}
                  </div>
                );
              })}
            </div>
          </>
        )}
      </section>
    </>
  );
}
