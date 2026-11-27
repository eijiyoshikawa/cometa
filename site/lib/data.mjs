// Model figures exported by finance/model/export_site.py, plus number formatting helpers.
import fs from "node:fs";
import path from "node:path";

// Server-only: read at build time (also lets plain Node scripts such as scripts/check-charts.mjs import this module).
const model = JSON.parse(fs.readFileSync(path.join(process.cwd(), "data", "model.json"), "utf8"));

export { model };

export const man = (yen, { sign = false, digits = 0 } = {}) => {
  const v = (yen ?? 0) / 10000;
  const s = Math.abs(v).toLocaleString("ja-JP", { minimumFractionDigits: digits, maximumFractionDigits: digits });
  if (Math.abs(v) < 0.5 * 10 ** -digits) return "0";
  if (v < 0) return `−${s}`;
  return sign ? `+${s}` : s;
};

export const pct = (r, digits = 0) => `${((r ?? 0) * 100).toFixed(digits)}%`;

export const sum = (arr, from = 0, to = arr.length) => arr.slice(from, to).reduce((a, b) => a + b, 0);

const firstIndex = (arr, pred) => arr.findIndex(pred);

// Headline figures for the home page, derived from the model so the site never drifts from the workbook.
export function headline() {
  const a = model.annual;
  const opSum = sum(a.op_profit, 0, 5);
  const firstProfitYear = firstIndex(a.op_profit, (v) => v > 0) + 1;
  const base = model.sensitivity.find((c) => c.label.startsWith("基準")) ?? {};
  const downside = model.sensitivity.find((c) => c.label.startsWith("新規入会全体 −30%")) ?? {};
  const equityNegYears = a.company_equity.slice(0, 5).map((v, i) => (v < 0 ? i + 1 : null)).filter(Boolean);
  return {
    opSum,
    opByYear: a.op_profit.slice(0, 5),
    firstProfitYear,
    revenue5: a.revenue[4],
    members5: a.members[4],
    cashMin: base.cash_min ?? Math.min(...a.cash_min.slice(1, 5)),
    paybackOpen: model.kpi.payback_open,
    npv5: model.kpi.npv5,
    irr5: model.kpi.irr5,
    downsideOpSum: downside.op_sum,
    downsideTopup: downside.topup,
    downsideCashMin: downside.cash_min,
    equityMin: Math.min(...a.company_equity.slice(0, 5)),
    equityNegYears,
    util2: base.util2,
    util5: base.util5,
  };
}
