"use client";
import {
  Area, Bar, CartesianGrid, Cell, ComposedChart, Legend, Line, ReferenceLine,
  ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";

const C = { navy: "#34406b", brand: "#a8475f", good: "#2f7d6d", bad: "#b4412b", gray: "#9a948b", soft: "#c9cbe0" };
const toMan = (v) => Math.round((v ?? 0) / 1000) / 10; // 円 → 万円（小数1桁）
const fmtMan = (v) => `${Number(v).toLocaleString("ja-JP")}万円`;
const axisMan = (v) => `${Number(v).toLocaleString("ja-JP")}`;
const tick = { fontSize: 12, fill: "#4a4a4a" };

function Box({ children, height = 320 }) {
  return (
    <div className="chart-box" style={{ height }}>
      <ResponsiveContainer width="100%" height="100%">{children}</ResponsiveContainer>
    </div>
  );
}

const shortYears = (years) => years.map((y) => y.replace(/（.*）/, ""));

export function AnnualChart({ years, revenue, opProfit }) {
  const data = shortYears(years).slice(0, 5).map((y, i) => ({ y, 売上高: toMan(revenue[i]), 営業利益: toMan(opProfit[i]) }));
  return (
    <Box>
      <ComposedChart data={data} margin={{ top: 10, right: 12, left: 4, bottom: 0 }}>
        <CartesianGrid stroke="#eee7dc" vertical={false} />
        <XAxis dataKey="y" tick={tick} />
        <YAxis tick={tick} tickFormatter={axisMan} width={56} unit="" />
        <Tooltip formatter={(v) => fmtMan(v)} />
        <Legend />
        <ReferenceLine y={0} stroke={C.gray} />
        <Bar isAnimationActive={false} dataKey="売上高" fill={C.navy} radius={[6, 6, 0, 0]} />
        <Bar isAnimationActive={false} dataKey="営業利益" fill={C.good} radius={[6, 6, 0, 0]}>
          {data.map((d) => <Cell key={d.y} fill={d.営業利益 < 0 ? C.bad : C.good} />)}
        </Bar>
      </ComposedChart>
    </Box>
  );
}

const EVENTS = [
  ["2027-04", "融資の実行"],
  ["2027-10", "物件の売却", "insideTopLeft"],
  ["2027-11", "役員報酬の開始"],
  ["2029-05", "公庫の返済開始"],
];

export function CashChart({ months, cash, floor, until = 60 }) {
  const data = months.slice(0, until).map((m, i) => ({ m, 月末の現預金: toMan(cash[i]), 最低維持ライン: toMan(floor[i]) }));
  return (
    <Box height={340}>
      <ComposedChart data={data} margin={{ top: 24, right: 12, left: 4, bottom: 0 }}>
        <CartesianGrid stroke="#eee7dc" vertical={false} />
        <XAxis dataKey="m" tick={tick} interval={11} />
        <YAxis tick={tick} tickFormatter={axisMan} width={56} />
        <Tooltip formatter={(v) => fmtMan(v)} />
        <Legend />
        {EVENTS.map(([m, label, position]) => (
          <ReferenceLine key={m} x={m} stroke={C.soft} strokeDasharray="4 4" label={{ value: label, position: position ?? "top", fontSize: 11, fill: "#6b6b6b" }} />
        ))}
        <Area isAnimationActive={false} type="monotone" dataKey="月末の現預金" stroke={C.navy} fill="#dfe3f1" strokeWidth={2} />
        <Line isAnimationActive={false} type="stepAfter" dataKey="最低維持ライン" stroke={C.brand} strokeDasharray="6 4" dot={false} strokeWidth={2} />
      </ComposedChart>
    </Box>
  );
}

export function MembersChart({ months, members, newJoins, until = 60 }) {
  const data = months.slice(0, until).map((m, i) => ({ m, 在籍会員: Math.round(members[i] * 10) / 10, 新規入会: Math.round(newJoins[i] * 10) / 10 }));
  return (
    <Box>
      <ComposedChart data={data} margin={{ top: 10, right: 12, left: 4, bottom: 0 }}>
        <CartesianGrid stroke="#eee7dc" vertical={false} />
        <XAxis dataKey="m" tick={tick} interval={11} />
        <YAxis yAxisId="l" tick={tick} width={40} />
        <YAxis yAxisId="r" orientation="right" tick={tick} width={32} />
        <Tooltip formatter={(v) => `${v}人`} />
        <Legend />
        <Area isAnimationActive={false} yAxisId="l" type="monotone" dataKey="在籍会員" stroke={C.brand} fill="#f3d9e0" strokeWidth={2} />
        <Bar isAnimationActive={false} yAxisId="r" dataKey="新規入会" fill={C.navy} barSize={6} />
      </ComposedChart>
    </Box>
  );
}

export function UtilChart({ months, util, until = 60 }) {
  const data = months.slice(0, until).map((m, i) => ({ m, 稼働率: Math.round(util[i] * 1000) / 10 }));
  return (
    <Box height={280}>
      <ComposedChart data={data} margin={{ top: 16, right: 12, left: 4, bottom: 0 }}>
        <CartesianGrid stroke="#eee7dc" vertical={false} />
        <XAxis dataKey="m" tick={tick} interval={11} />
        <YAxis tick={tick} width={44} unit="%" />
        <Tooltip formatter={(v) => `${v}%`} />
        <ReferenceLine y={100} stroke={C.bad} strokeDasharray="6 4" label={{ value: "上限100%", position: "insideTopLeft", fontSize: 11, fill: C.bad }} />
        <ReferenceLine y={110} stroke="#e0a63a" strokeDasharray="2 4" label={{ value: "110%＝業務委託を検討", position: "insideTopRight", fontSize: 11, fill: "#a06d12" }} />
        <Line isAnimationActive={false} type="monotone" dataKey="稼働率" stroke={C.navy} dot={false} strokeWidth={2} />
      </ComposedChart>
    </Box>
  );
}

export function EquityChart({ years, equity }) {
  const data = shortYears(years).slice(0, 5).map((y, i) => ({ y, 純資産: toMan(equity[i]) }));
  return (
    <Box height={280}>
      <ComposedChart data={data} margin={{ top: 10, right: 12, left: 4, bottom: 0 }}>
        <CartesianGrid stroke="#eee7dc" vertical={false} />
        <XAxis dataKey="y" tick={tick} />
        <YAxis tick={tick} tickFormatter={axisMan} width={56} />
        <Tooltip formatter={(v) => fmtMan(v)} />
        <ReferenceLine y={0} stroke={C.gray} />
        <Bar isAnimationActive={false} dataKey="純資産" fill={C.good} radius={[6, 6, 0, 0]}>
          {data.map((d) => <Cell key={d.y} fill={d.純資産 < 0 ? C.bad : C.good} />)}
        </Bar>
      </ComposedChart>
    </Box>
  );
}

export function SensitivityChart({ cases }) {
  const data = cases.map((c) => ({ label: c.short, value: toMan(c.op_sum), base: c.base }));
  return (
    <Box height={Math.max(300, data.length * 34 + 40)}>
      <ComposedChart layout="vertical" data={data} margin={{ top: 4, right: 24, left: 8, bottom: 0 }}>
        <CartesianGrid stroke="#eee7dc" horizontal={false} />
        <XAxis type="number" tick={tick} tickFormatter={axisMan} />
        <YAxis type="category" dataKey="label" tick={{ fontSize: 12, fill: "#1a1a1a" }} width={150} />
        <Tooltip formatter={(v) => fmtMan(v)} />
        <ReferenceLine x={0} stroke={C.gray} />
        <Bar isAnimationActive={false} dataKey="value" name="5年間の営業利益の合計" radius={[0, 6, 6, 0]} barSize={18}>
          {data.map((d) => <Cell key={d.label} fill={d.base ? C.navy : d.value < 0 ? C.bad : C.good} />)}
        </Bar>
      </ComposedChart>
    </Box>
  );
}
