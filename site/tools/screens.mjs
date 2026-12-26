// Opens every page in a real browser at phone and desktop widths in light and dark mode.
// Saves screenshots and fails on sideways overflow, console/page errors, external requests,
// overlapping or clipped chart labels, or axe-core violations (including contrast and tap size).
//
// Run: npm run screens             (run npm run build first)
//      npm run screens -- <folder>
import { mkdir, readFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import { chromium } from "playwright-core";
import { preview } from "vite";

const PAGES = {
  seeds: "#/",
  "venture-contented": "#/venture/contented",
  "venture-exaba": "#/venture/exaba",
  "venture-count": "#/venture/count",
  "venture-marloo": "#/venture/marloo",
  "compare-default": "#/compare/contented/marloo",
  "compare-three": "#/compare/contented/marloo/heidi",
  range: "#/range",
  record: "#/record",
  method: "#/method",
};

const root = fileURLToPath(new URL("..", import.meta.url));
const folder = process.argv[2] ?? `${root}screens`;
await mkdir(folder, { recursive: true });
const axe = await readFile(new URL("../node_modules/axe-core/axe.min.js", import.meta.url), "utf8");

const server = await preview({
  root,
  preview: { port: 8180, strictPort: true, host: "127.0.0.1" },
  logLevel: "silent",
});
const home = "http://127.0.0.1:8180/";
const browser = await chromium
  .launch({ channel: "chrome" })
  .catch(() => chromium.launch({ channel: "msedge" }));
const problems = [];
let pictures = 0;

async function look(theme, size, width, height) {
  const page = await browser.newPage({
    viewport: { width, height },
    colorScheme: theme,
    deviceScaleFactor: 1,
  });
  let name = "";
  page.on("console", (m) => m.type() === "error" && problems.push(`${name}: ${m.text()}`));
  page.on("pageerror", (e) => problems.push(`${name}: ${e.message}`));
  page.on("request", (r) => {
    if (!/^(data|blob):/.test(r.url()) && !r.url().startsWith(home)) {
      problems.push(`${name}: contacted ${r.url()}`);
    }
  });

  for (const [title, hash] of Object.entries(PAGES)) {
    name = `${title}-${size}-${theme}`;
    await page.goto("about:blank");
    await page.goto(home + hash);
    await page.evaluate(() => document.fonts.ready);

    const wide = await page.evaluate(() => document.documentElement.scrollWidth);
    if (wide > width) problems.push(`${name}: scrolls sideways, ${wide} px wide in ${width}`);

    const labels = await page.evaluate(() => {
      const texts = [...document.querySelectorAll(".chart text")]
        .filter((t) => t.textContent?.trim() !== "×")
        .map((t) => {
          const svg = t.closest("svg");
          const vb = svg?.getAttribute("viewBox")?.split(/\s+/).map(Number) ?? [];
          const svgRect = svg?.getBoundingClientRect();
          const scale = vb[2] && svgRect ? svgRect.width / vb[2] : 1;
          const renderedSize = parseFloat(getComputedStyle(t).fontSize) * scale;
          return [t.textContent, t.getBoundingClientRect(), renderedSize];
        });
      const over = texts.flatMap(([a, p], i) =>
        texts
          .slice(i + 1)
          .filter(
            ([, q]) =>
              p.left < q.right &&
              q.left < p.right &&
              p.top + 3 < q.bottom - 3 &&
              q.top + 3 < p.bottom - 3,
          )
          .map(([b]) => `${a} overlaps ${b}`),
      );
      const badSize = texts
        .filter(([, , sz]) => sz < 9.5 || sz > 16)
        .map(([a, , sz]) => `${a} rendered at ${sz.toFixed(1)} px`);
      return [
        ...over,
        ...texts.filter(([, p]) => p.right > innerWidth).map(([a]) => `${a} runs off screen`),
        ...badSize,
      ];
    });
    for (const issue of labels) problems.push(`${name}: chart label: ${issue}`);

    await page.evaluate(axe);
    const found = await page.evaluate(() =>
      window.axe.run({ rules: { "target-size": { enabled: true } } }),
    );
    for (const v of found.violations) {
      problems.push(`${name}: ${v.id}: ${v.nodes[0].target} ${v.nodes[0].failureSummary}`);
    }

    await page.screenshot({ path: `${folder}/${name}.png`, fullPage: true });
    pictures += 1;
  }
  await page.close();
}

await Promise.all(
  ["light", "dark"].flatMap((theme) => [
    look(theme, "phone360", 360, 780),
    look(theme, "phone", 390, 844),
    look(theme, "desktop", 1280, 900),
  ]),
);
await browser.close();
await server.close();
problems.forEach((p) => console.log("PROBLEM", p));
console.log(
  `Screens: ${pictures} pictures in ${folder}. ${problems.length || "No"} problem${problems.length === 1 ? "" : "s"}.`,
);
process.exit(problems.length ? 1 : 0);
