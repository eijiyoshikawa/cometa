// Sanity check: every chart builds and has non-empty, finite data (run: node scripts/check-charts.mjs).
import { charts } from "../lib/charts.mjs";
let bad = 0;
for (const [id, c] of Object.entries(charts())) {
  const rows = c.config.kind === "scatter" ? c.config.groups.flatMap((g) => g.points) : c.config.data;
  const vals = rows.flatMap((r) => Object.values(r).filter((v) => typeof v === "number"));
  const broken = !rows.length || vals.some((v) => !Number.isFinite(v)) || vals.every((v) => v === 0);
  if (broken) bad += 1;
  console.log(`${broken ? "NG" : "ok"} ${id}: ${rows.length} rows`, JSON.stringify(rows.slice(0, 2)).slice(0, 160));
}
process.exit(bad ? 1 : 0);
