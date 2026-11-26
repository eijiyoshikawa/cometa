// Copy the downloadable deliverables (xlsx / docx / csv) from the repository into public/files/.
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, "..", "..");
const dest = path.resolve(here, "..", "public", "files");

const groups = [
  ["finance", (f) => f === "orbits_financial_model.xlsx"],
  ["finance/exports", (f) => f.endsWith(".csv")],
  ["plan", (f) => f.endsWith(".docx")],
  ["research", (f) => f === "orbits_market_research.xlsx"],
];

fs.rmSync(dest, { recursive: true, force: true });
fs.mkdirSync(dest, { recursive: true });
let count = 0;
for (const [dir, keep] of groups) {
  const src = path.join(root, dir);
  if (!fs.existsSync(src)) continue;
  for (const f of fs.readdirSync(src).filter(keep)) {
    fs.copyFileSync(path.join(src, f), path.join(dest, f));
    count += 1;
  }
}
console.log(`copied ${count} files to public/files`);
