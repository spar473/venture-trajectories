import { fmtUsd, site } from "../data";
import { links } from "../route";

export function Record() {
  const { entries, status_text } = site.record;
  const sorted = [...entries].sort((a, b) => a.check_after.localeCompare(b.check_after));

  return (
    <>
      <h1 tabIndex={-1}>Track record</h1>
      <p className="lead">{status_text}</p>
      <p className="s m">
        A public, dated log of every shown AI Series A range, saved before two years pass. With five ventures
        and rates near 15 in 100, seeing none raise is quite likely even if the ranges are right, so this log
        cannot prove they are honest. Hashes catch accidental edits; the public Git history is stronger
        evidence.
      </p>

      <table className="stack">
        <caption className="vh">Saved ranges waiting to be checked</caption>
        <thead>
          <tr>
            <th scope="col">Venture</th>
            <th scope="col">Saved on</th>
            <th scope="col">Check after</th>
            <th scope="col">Seed and age</th>
            <th scope="col">Saved Series A range (2y)</th>
            <th scope="col">Hash</th>
            <th scope="col">Outcome</th>
          </tr>
        </thead>
        <tbody>
          {sorted.map((entry) => {
            const label =
              entry.low_pct === 0
                ? `up to ${entry.high_pct} in 100`
                : entry.low_pct === entry.high_pct
                  ? `about ${entry.high_pct} in 100`
                  : `${entry.low_pct} to ${entry.high_pct} in 100`;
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
                <td data-l="Hash">
                  <code className="hash">{entry.entry_hash.slice(0, 12)}</code>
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
