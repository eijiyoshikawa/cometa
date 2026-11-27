"use client";
// One chart component driven by a plain-data config (so server components can pass it as props).
// config: { kind: "xy" | "hbar" | "scatter", data, x, series: [{ key, name, type: "bar"|"line"|"area", color, stack, axis }],
//           unit, rightUnit, refLines: [{ x | y, label, color, axis }], height, colorBySign, xInterval }
import {
  Area, Bar, CartesianGrid, Cell, ComposedChart, Legend, Line, ReferenceLine, ResponsiveContainer,
  Scatter, ScatterChart, Tooltip, XAxis, YAxis, ZAxis,
} from "recharts";

const COLORS = { navy: "#34406b", brand: "#a8475f", good: "#2f7d6d", bad: "#b4412b", gray: "#9a948b", gold: "#c48a1c", sky: "#5b7fb8", plum: "#7a4f8a", sand: "#c9b79c", teal: "#4f9d95" };
const col = (c) => COLORS[c] ?? c ?? COLORS.navy;
const num = (v, d = 0) => Number(v).toLocaleString("ja-JP", { maximumFractionDigits: d, minimumFractionDigits: 0 });

const FMT = {
  man: (v) => `${num(v, 1)}万円`,
  yen: (v) => `${num(v)}円`,
  pct: (v) => `${num(v, 1)}%`,
  people: (v) => `${num(v, 1)}人`,
  count: (v) => `${num(v)}件`,
  times: (v) => `${num(v, 1)}倍`,
  days: (v) => `${num(v, 1)}日`,
  plain: (v) => num(v, 1),
};
const AXIS = {
  man: (v) => num(v), yen: (v) => num(v), pct: (v) => `${num(v)}%`, people: (v) => num(v), count: (v) => num(v),
  times: (v) => `${num(v, 1)}`, days: (v) => num(v), plain: (v) => num(v),
};
const tick = { fontSize: 12, fill: "#4a4a4a" };

function refLine(r, i) {
  const common = { key: i, stroke: col(r.color ?? "gray"), strokeDasharray: r.dash ?? "5 4" };
  const label = r.label ? { value: r.label, position: r.position ?? (r.x !== undefined ? "top" : "insideTopLeft"), fontSize: 11, fill: col(r.color ?? "gray") } : undefined;
  return r.x !== undefined
    ? <ReferenceLine {...common} x={r.x} label={label} yAxisId={r.axis ?? "l"} />
    : <ReferenceLine {...common} y={r.y} label={label} yAxisId={r.axis ?? "l"} />;
}

function XYChart({ c }) {
  const fmt = FMT[c.unit] ?? FMT.plain;
  const fmtR = FMT[c.rightUnit] ?? fmt;
  const byKey = Object.fromEntries(c.series.map((s) => [s.key, s]));
  const hasRight = c.series.some((s) => s.axis === "r");
  return (
    <ComposedChart data={c.data} margin={{ top: 22, right: hasRight ? 8 : 16, left: 4, bottom: 0 }}>
      <CartesianGrid stroke="#eee7dc" vertical={false} />
      <XAxis dataKey={c.x} tick={tick} interval={c.xInterval ?? "preserveStartEnd"} />
      <YAxis yAxisId="l" tick={tick} tickFormatter={AXIS[c.unit] ?? AXIS.plain} width={60} />
      {hasRight && <YAxis yAxisId="r" orientation="right" tick={tick} tickFormatter={AXIS[c.rightUnit] ?? AXIS.plain} width={52} />}
      <Tooltip formatter={(v, name, item) => ((byKey[item?.dataKey]?.axis === "r") ? fmtR(v) : fmt(v))} />
      <Legend wrapperStyle={{ fontSize: 13 }} />
      <ReferenceLine y={0} yAxisId="l" stroke="#bdb6ab" />
      {(c.refLines ?? []).map(refLine)}
      {c.series.map((s) => {
        const props = { key: s.key, dataKey: s.key, name: s.name, yAxisId: s.axis ?? "l" };
        if (s.type === "line") return <Line isAnimationActive={false} {...props} type="monotone" stroke={col(s.color)} strokeWidth={2.5} dot={c.data.length <= 12} strokeDasharray={s.dash} />;
        if (s.type === "area") return <Area isAnimationActive={false} {...props} type="monotone" stroke={col(s.color)} fill={col(s.color)} fillOpacity={0.15} strokeWidth={2} />;
        return (
          <Bar isAnimationActive={false} {...props} fill={col(s.color)} stackId={s.stack} radius={s.stack ? undefined : [5, 5, 0, 0]} maxBarSize={56}>
            {c.colorBySign && c.data.map((d, i) => <Cell key={i} fill={d[s.key] < 0 ? COLORS.bad : col(s.color)} />)}
          </Bar>
        );
      })}
    </ComposedChart>
  );
}

function HBarChart({ c }) {
  const fmt = FMT[c.unit] ?? FMT.plain;
  const s = c.series[0];
  return (
    <ComposedChart layout="vertical" data={c.data} margin={{ top: 8, right: 28, left: 8, bottom: 0 }}>
      <CartesianGrid stroke="#eee7dc" horizontal={false} />
      <XAxis type="number" tick={tick} tickFormatter={AXIS[c.unit] ?? AXIS.plain} scale={c.log ? "log" : "auto"} domain={c.log ? ["auto", "auto"] : undefined} />
      <YAxis type="category" dataKey={c.x} tick={{ fontSize: 12, fill: "#1a1a1a" }} width={c.labelWidth ?? 170} />
      <Tooltip formatter={(v) => fmt(v)} />
      <ReferenceLine x={0} stroke="#bdb6ab" />
      {(c.refLines ?? []).map((r, i) => <ReferenceLine key={i} x={r.x} stroke={col(r.color ?? "gray")} strokeDasharray="5 4" label={r.label ? { value: r.label, position: "top", fontSize: 11, fill: col(r.color ?? "gray") } : undefined} />)}
      <Bar isAnimationActive={false} dataKey={s.key} name={s.name} radius={[0, 5, 5, 0]} barSize={18}>
        {c.data.map((d, i) => (
          <Cell key={i} fill={d.highlight ? COLORS.brand : c.colorBySign ? (d[s.key] < 0 ? COLORS.bad : COLORS.good) : col(d.color ?? s.color)} />
        ))}
      </Bar>
    </ComposedChart>
  );
}

function Scatterplot({ c }) {
  const fx = FMT[c.xUnit] ?? FMT.plain;
  const fy = FMT[c.unit] ?? FMT.plain;
  return (
    <ScatterChart margin={{ top: 16, right: 20, left: 4, bottom: 8 }}>
      <CartesianGrid stroke="#eee7dc" />
      <XAxis type="number" dataKey="x" name={c.xLabel} tick={tick} tickFormatter={AXIS[c.xUnit] ?? AXIS.plain} label={{ value: c.xLabel, position: "insideBottom", offset: -4, fontSize: 12 }} />
      <YAxis type="number" dataKey="y" name={c.yLabel} tick={tick} tickFormatter={AXIS[c.unit] ?? AXIS.plain} width={60} />
      <ZAxis range={[60, 60]} />
      <Tooltip cursor={{ strokeDasharray: "3 3" }} content={({ payload }) => {
        const p = payload?.[0]?.payload;
        if (!p) return null;
        return <div style={{ background: "#fff", border: "1px solid #e8e2d9", padding: "6px 10px", borderRadius: 8, fontSize: 12 }}><strong>{p.label}</strong><br />{c.xLabel}：{fx(p.x)}<br />{c.yLabel}：{fy(p.y)}</div>;
      }} />
      <Legend wrapperStyle={{ fontSize: 13 }} />
      {(c.refLines ?? []).map((r, i) => <ReferenceLine key={i} y={r.y} stroke={col(r.color ?? "gray")} strokeDasharray="5 4" label={{ value: r.label, position: "insideTopLeft", fontSize: 11, fill: col(r.color ?? "gray") }} />)}
      {c.groups.map((g) => <Scatter isAnimationActive={false} key={g.name} name={g.name} data={g.points} fill={col(g.color)} shape={g.shape ?? "circle"} />)}
    </ScatterChart>
  );
}

export default function GenericChart({ config }) {
  const height = config.height ?? (config.kind === "hbar" ? Math.max(240, config.data.length * 34 + 40) : 340);
  const Chart = config.kind === "hbar" ? HBarChart : config.kind === "scatter" ? Scatterplot : XYChart;
  return (
    <div className="chart-box" style={{ height }}>
      <ResponsiveContainer width="100%" height="100%"><Chart c={config} /></ResponsiveContainer>
    </div>
  );
}
