import { useState } from "react";
import { site } from "../data";
import { RangeBar } from "../parts/RangeBar";
import { links } from "../route";

export function Seeds() {
  const [query, setQuery] = useState("");
  const [industry, setIndustry] = useState("all");
  const term = query.trim().toLowerCase();

  const shown = site.seeds.filter((seed) => {
    if (industry !== "all" && seed.industry !== industry) return false;
    if (!term) return true;
    return [seed.name, seed.industry, seed.what, seed.place].join(" ").toLowerCase().includes(term);
  });
  const active = term !== "" || industry !== "all";

  return (
    <>
      <h1 tabIndex={-1}>Recent New Zealand seeds</h1>
      <p className="lead">
        See how much young New Zealand startups have raised, which earlier startups looked similar, and how
        often AI seeds go on to raise a Series A.
      </p>
      <div className="bar">
        <label className="vh" htmlFor="seed-search">
          Search startups
        </label>
        <input
          id="seed-search"
          type="search"
          placeholder="Search name or industry"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
        <label className="vh" htmlFor="seed-industry">
          Filter by industry
        </label>
        <select id="seed-industry" value={industry} onChange={(e) => setIndustry(e.target.value)}>
          <option value="all">All industries</option>
          {site.industries.map((ind) => (
            <option key={ind} value={ind}>
              {ind}
            </option>
          ))}
        </select>
        {active && (
          <button
            type="button"
            onClick={() => {
              setQuery("");
              setIndustry("all");
            }}
          >
            Clear
          </button>
        )}
      </div>
      <p className="s m">
        Only AI products get the outside range (0 to {site.scale_max} in 100), counting only seeds still
        without a Series A at that age. Seed age shifts it. Newest seed first.
      </p>

      <div className="seed-head" aria-hidden="true">
        <span>Venture</span>
        <span>Seed age</span>
        <span>Seed size</span>
        <span>Look-alikes</span>
        <span>AI Series A range (2 years)</span>
      </div>

      {shown.length === 0 ? (
        <p className="m">No matching startups.</p>
      ) : (
        <ul className="plain" aria-label="Recent New Zealand seeds">
          {shown.map((seed) => (
            <li key={seed.id} style={{ margin: 0, maxWidth: "none" }}>
              <a className="seed-row" href={links.venture(seed.id)}>
                <span className="seed-main">
                  <b>{seed.name}</b>
                  <span className="sub">
                    {seed.industry}. Seeded {seed.seed_date_words}.
                  </span>
                </span>
                <span className="seed-meta" data-l="Seed age">
                  {seed.age_words}
                </span>
                <span className="seed-meta amount" data-l="Seed size">
                  {seed.seed_size_text}
                </span>
                <span className="seed-meta seed-alike" data-l="Look-alikes">
                  {seed.look_alikes.eligible ? seed.look_alikes.total : "Early rounds missing"}
                </span>
                <span className="seed-range">
                  {seed.range.shown && <span className="sub phone-only">AI Series A within 2 years</span>}
                  <RangeBar range={seed.range} />
                </span>
              </a>
            </li>
          ))}
        </ul>
      )}

      <section aria-labelledby="past-heading">
        <h2 id="past-heading">Past two years or without a Seed round</h2>
        <p className="s m">Read their full timelines on Venture Histories.</p>
        <ul className="plain past-list">
          {site.past_seeds.map((item) => (
            <li key={item.id}>
              <span>
                <b>{item.name}</b>
                <span className="sub">
                  {item.reason}. {item.status}.
                </span>
              </span>
              <a href={item.venture_histories_url}>View on Venture Histories</a>
            </li>
          ))}
        </ul>
      </section>
    </>
  );
}
