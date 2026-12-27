// Check frames, one shared browser: node stills.mjs NAME second second ...   writes out/NAME.jpg, three frames a row.
import { execFileSync } from "node:child_process";
import { mkdirSync } from "node:fs";
import { openBrowser, renderStill, selectComposition } from "@remotion/renderer";

const [name, ...times] = process.argv.slice(2);
const dir = `out/stills-${name}`;
mkdirSync(dir, { recursive: true });
const browser = await openBrowser("chrome");
const shared = { serveUrl: "out/bundle", puppeteerInstance: browser };
const composition = await selectComposition({ ...shared, id: "Main" }); // fails here if a timing check fails
console.log(`cut is ${(composition.durationInFrames / 30).toFixed(1)} s`);
for (const t of times) await renderStill({ ...shared, composition, frame: Math.round(t * 30), output: `${dir}/${t}.jpg`, imageFormat: "jpeg", scale: 0.4 });
await browser.close({ silent: true });
const rows = Math.ceil(times.length / 3);
const files = times.flatMap((t) => ["-i", `${dir}/${t}.jpg`]);
const layout = times.map((_, i) => `${(i % 3) * 768}_${Math.floor(i / 3) * 432}`).join("|");
execFileSync("ffmpeg", ["-v", "error", "-y", ...files, "-filter_complex", times.length > 1 ? `xstack=inputs=${times.length}:layout=${layout}:fill=black` : "null", "-frames:v", "1", `out/${name}.jpg`]);
console.log(`out/${name}.jpg, ${rows} rows`);
