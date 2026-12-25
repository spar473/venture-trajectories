import { links } from "../route";

export function Missing() {
  return (
    <>
      <h1 tabIndex={-1}>Page not found</h1>
      <p className="lead">That link does not match a page on this site.</p>
      <a className="button" href={links.seeds}>
        Back to Seeds
      </a>
    </>
  );
}
