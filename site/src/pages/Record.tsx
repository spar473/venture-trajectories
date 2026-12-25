import { fmtUsd, site } from "../data";
import { links } from "../route";

export function Record() {
  const { entries, status_text } = site.record;

  return (
    <>
      <h1 tabIndex={-1}>Track record</h1>
      <p className="lead">{status_text}</p>
      <p className="s m">
        Every shown range is saved with a hash link before two years pass. It is checked only after each
        startup reaches two years from its first Seed.
      </p>

      <table className="stack">
        <caption className="vh">Saved ranges waiting to be checked</caption>
        <thead>
          <tr>
            <th scope="col">Venture</th>
            <th scope="col">Saved on</th>
            <th scope="col">Check after</th>
            <th scope="col">Seed and age</th>
            <th scope="col">Saved range</th>
            <th scope="col">Outcome</th>
          </tr>
        </thead>
        <tbody>
          {entries.map((entry) => {
            const label =
              entry.low_pct === 0 ? `up to ${entry.high_pct} in 100` : `${entry.low_pct} to ${entry.high_pct} in 100`;
            return (
              <tr key={entry.id}>
                <th scope="row">
                  <a href={links.venture(entry.venture_id)}>{entry.venture_name}</a>
                </th>
                <td data-l="Saved">{entry.recorded_on}</td>
                <td data-l="Check after">{entry.check_after}</td>
                <td data-l="Seed and age">
                  {fmtUsd(entry.seed_usd_m)} at {Math.round(entry.age_months)}m
                </td>
                <td data-l="Saved range">
                  {label} ({entry.group_size} seeds)
                </td>
                <td data-l="Outcome">{entry.outcome ?? "Pending"}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </>
  );
}
