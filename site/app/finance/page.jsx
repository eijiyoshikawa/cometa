import { ChartGrid } from "@/components/ChartFigure.jsx";
import Link from "next/link";
import { AnnualChart, CashChart, EquityChart, MembersChart, SensitivityChart, UtilChart } from "@/components/Charts.jsx";
import { headline, man, model, pct, sum } from "@/lib/data.mjs";

export const metadata = { title: "財務ダッシュボード" };

// Sensitivity cases shown in the chart, with short labels for a first-time reader.
const PICK = [
  ["シナリオ：楽観", "うまくいった場合"],
  ["新規入会全体 +30%", "入会 3割増"],
  ["価格 +20%", "価格 2割上げ"],
  ["中途退会率 −30%", "途中退会 3割減"],
  ["成婚率 +20%", "成婚 2割増"],
  ["基準（採用シナリオ・採用価格）", "標準（今の計画）"],
  ["成婚率 −20%", "成婚 2割減"],
  ["中途退会率 +30%", "途中退会 3割増"],
  ["価格 −20%（初期費用・月会費・成婚料）", "価格 2割下げ"],
  ["自然流入 −30%（新規全体で約−22%）", "紹介・SNSの入会 3割減"],
  ["新規入会全体 −30%（自然流入−30%・広告効率−30%）", "入会 3割減"],
  ["シナリオ：悲観（アップサイド/ダウンサイドの総合）", "悪いことが重なった場合"],
];

const ROWS = [
  ["新規入会（人）", "new", "num"],
  ["期末の在籍会員（人）", "members", "num"],
  ["売上高", "revenue", "man"],
  ["営業利益", "op_profit", "man"],
  ["経常利益（利息を引いた後）", "ordinary", "man"],
  ["当期純利益（税金を引いた後）", "net", "man"],
  ["期末の現預金", "cash_end", "man"],
  ["会社全体の純資産", "company_equity", "man"],
];

function cell(kind, v) {
  if (kind === "num") return (Math.round(v * 10) / 10).toLocaleString("ja-JP");
  return man(v, { sign: v < 0 });
}

export default function Finance() {
  const h = headline();
  const a = model.annual;
  const cases = PICK.map(([label, short]) => {
    const c = model.sensitivity.find((x) => x.label === label);
    return c ? { ...c, short, base: label.startsWith("基準") } : null;
  }).filter(Boolean);
  const fin = model.financing;
  return (
    <>
      <div className="page-head">
        <span className="eyebrow">数字を見る</span>
        <h1>財務ダッシュボード</h1>
        <p className="lead">
          財務モデル（Excel）の数字をグラフにしたページです。各グラフの上に「見方」を書いています。
          数字は標準シナリオ（B案の料金・公庫700万円・2年目から簡易課税）で、金額はすべて万円・税込です。
        </p>
      </div>

      <section className="section">
        <h2>1. 年ごとの売上と営業利益</h2>
        <p className="section__lead">
          <strong>見方：</strong>紺が売上、緑・赤が営業利益（本業のもうけ。赤＝赤字）。
          5年間の営業利益の合計は約{man(sum(a.op_profit, 0, 5), { sign: true })}万円です。
          2年目に赤字が残るのは、役員報酬（月35万円）が始まる一方で、会員がまだ積み上がる途中だからです。
        </p>
        <div className="chart-card"><AnnualChart years={model.years} revenue={a.revenue} opProfit={a.op_profit} /></div>
      </section>

      <section className="section">
        <h2>1-2. 売上と費用の中身</h2>
        <p className="section__lead">売上を「入会時の費用・月会費・成婚料」に、費用を種類ごとに分けて積み上げたものです。</p>
        <ChartGrid ids={["revMix", "costMix"]} />
      </section>

      <section className="section">
        <h2>2. 手元のお金（月末の現預金）</h2>
        <p className="section__lead">
          <strong>見方：</strong>紺の面が毎月末の預金残高、ピンクの点線が「これを下回らないようにする」最低ライン（固定支出の2ヶ月分）です。
          2027年4月に融資700万円が入り、10月までに所有物件の売却代金（約500万円）が入って大きく増えます。その後は赤字の期間に少しずつ減り、黒字になると増えていきます。
          融資後の最低は約{man(h.cashMin)}万円で、点線を下回らないことが大事です。
        </p>
        <div className="chart-card"><CashChart months={model.months} cash={model.monthly.cash} floor={model.monthly.cash_floor} /></div>
        <div className="callout callout--warn">
          <p className="callout__title">開業直後は余裕がありません</p>
          <p>
            2026年12月末の残高は約{man(model.monthly.cash[1])}万円の見込みです。他社への貸付金200万円の回収（2027年1月）が遅れた場合は、
            代表の立替で補う決定になっています。
          </p>
        </div>
      </section>

      <section className="section">
        <h2>2-2. お金の流れと、投じたお金の回収</h2>
        <p className="section__lead">お金の出入りを3つに分けたものと、累計のフリーキャッシュフロー（元が取れたかどうか）です。</p>
        <ChartGrid ids={["cfSplit", "cumFcf"]} />
      </section>

      <section className="section">
        <h2>3. 会員数</h2>
        <p className="section__lead">
          <strong>見方：</strong>ピンクの面が在籍している会員数、紺の棒が毎月の新規入会です。
          入会しても成婚や途中退会で会員は減るため、在籍数は少しずつ増えて5年目に約{Math.round(a.members[4])}名で落ち着く計画です。
          売上のほとんどはこの在籍数で決まります。
        </p>
        <div className="chart-card"><MembersChart months={model.months} members={model.monthly.members} newJoins={model.monthly.new} /></div>
      </section>

      <div className="grid-2">
        <section className="section">
          <h2>4. 会社全体の純資産</h2>
          <p className="section__lead">
            <strong>見方：</strong>会社の正味の財産（既存の純資産50万円＋Orbitsの利益の累計）。
            赤はマイナス（債務超過）です。{h.equityNegYears.join("・")}年目はマイナスですが、黒字が続く4年目にプラスに戻る見込みです。
            融資の面談では「いつ解消するか」を説明します。
          </p>
          <div className="chart-card"><EquityChart years={model.years} equity={a.company_equity} /></div>
        </section>
        <section className="section">
          <h2>5. 代表の稼働率</h2>
          <p className="section__lead">
            <strong>見方：</strong>代表が使える時間（月120時間）に対して、面談・お見合い対応・移動にかかる時間の割合です。
            100%を超えると人手が足りない状態です。2年目は約{pct(h.util2)}・5年目は約{pct(h.util5)}。
            110%を超えそうなら業務委託カウンセラーを前倒しする決定になっています。
          </p>
          <div className="chart-card"><UtilChart months={model.months} util={model.monthly.util} /></div>
        </section>
      </div>

      <section className="section">
        <h2>5-2. 黒字になるラインと、もうける力</h2>
        <p className="section__lead">損益分岐点（赤字にならない売上）と利益率、会員1人あたりの採算です。</p>
        <ChartGrid ids={["bep", "margins"]} />
        <div style={{ height: 16 }} />
        <ChartGrid ids={["ltvCac", "courseMix"]} />
      </section>

      <section className="section">
        <h2>6. 前提が外れたらどうなるか（感度分析）</h2>
        <p className="section__lead">
          <strong>見方：</strong>計画の前提を1つだけ変えたときの「5年間の営業利益の合計」です。紺が今の計画、緑はプラス、赤はマイナス。
          棒の長さの差が大きい前提ほど、結果を大きく左右する＝気をつけるべき前提です。
          「入会の数」と「価格」がいちばん効き、次に「途中退会の割合」が効くことがわかります。
        </p>
        <div className="chart-card"><SensitivityChart cases={cases} /></div>
        <p style={{ fontSize: ".9rem" }}>全ケースの詳しい表は <Link href="/docs/financial/">財務分析10 の第10章</Link> にあります。</p>
      </section>

      <section className="section">
        <h2>7. 5ヵ年計画の表</h2>
        <p className="section__lead">年度は11月〜翌年10月です。金額は万円。</p>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr><th>項目</th>{model.years.slice(0, 5).map((y, i) => <th key={y} className="num">{y}<br /><small>{model.year_ranges[i]}</small></th>)}</tr>
            </thead>
            <tbody>
              {ROWS.map(([label, key, kind]) => (
                <tr key={key}>
                  <td>{label}</td>
                  {a[key].slice(0, 5).map((v, i) => <td key={i} className={`num ${kind === "man" && v < 0 ? "neg" : ""}`}>{cell(kind, v)}</td>)}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="section">
        <h2>8. 借入額の比較</h2>
        <p className="section__lead">
          <strong>見方：</strong>公庫からいくら借りると、融資後の手元のお金がいちばん少ないときにいくら残るか。700万円（採用）なら約{man(h.cashMin)}万円残ります。
          減額された場合は、広告の時期を遅らせるなどで対応します。
        </p>
        <div className="table-wrap">
          <table className="data-table">
            <thead><tr><th>公庫の借入（10年・据置2年）</th><th className="num">融資後の最低の現預金</th><th className="num">5年間の営業利益の合計</th></tr></thead>
            <tbody>
              {fin.map((f) => (
                <tr key={f.label}>
                  <td>{f.label.replace("価格B × ", "").replace("・10年・据置24ヶ月", "")}</td>
                  <td className="num">{man(f.cash_min)}</td>
                  <td className="num">{man(f.op_sum, { sign: true })}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <ChartGrid ids={["loanBalance", "fundingSources"]} />
        <p style={{ fontSize: ".9rem" }}>
          もっと詳しい数字（月次の損益・資金繰り・試算表・借入返済表）は <Link href="/downloads/">ダウンロード</Link> の財務モデル（Excel）で見られます。
        </p>
      </section>
    </>
  );
}
