import ChartFigure, { ChartGrid } from "@/components/ChartFigure.jsx";
import Link from "next/link";
import { AnnualChart } from "@/components/Charts.jsx";
import { headline, man, model, pct } from "@/lib/data.mjs";

const TIMELINE = [
  ["2026-12-16", "リリース", "HP・SNS を公開し、無料の事前相談・LINE登録・入会の手続き・7エリアでの対面相談の受付を開始（入会と対面は 2026-12-08 の代表の回答で2月から前倒し）", false],
  ["2027-01末", "Gate 0", "事前相談15件・LINE登録75件を確認。届かなければ2月から広告を月10万円に", true],
  ["2027-02-01ごろ", "本格オープン", "広告を開始。公庫へ融資を申込（財務モデルの入会・売上は、まだこの月から【要見直し】）", false],
  ["2027-07末", "Gate 1", "入会ペース（月1.5名）と代表の稼働率（110%）を確認", true],
  ["2027-10まで", "物件の売却", "第5期までダンススタジオに使っていた自社物件を売却（手取り約500万円）", false],
  ["2027-11", "2年目スタート", "役員報酬（月30万円）の支給開始。最初の山場", false],
  ["2028-01末", "Gate 2", "方針転換の判断期限（入会 月2.5名・退会率7%）", true],
  ["2029-01末", "Gate 3", "撤退の判断期限（5年累計の見込み損失900万円）", true],
];

const READ_ORDER = [
  ["/service/", "事業の内容と料金プラン", "どんなサービスを、いくらで、どんな流れで提供するかのまとめです。"],
  ["/guide/", "経営計画書の読み方", "はじめての方向けに、お金の表の見方と用語をやさしく解説しています。"],
  ["/changes/", "原案からの変更点", "最初の案から、何を・なぜ変えたかの一覧です。変えなかった点も載せています。"],
  ["/docs/policy/", "経営指針書", "理念・方針・5ヵ年計画。経営者団体での発表の土台です。"],
  ["/finance/", "財務ダッシュボード", "売上・利益・手元のお金・会員数をグラフで見られます。"],
  ["/docs/launch/", "開業アクションプラン", "これからやることを期限順に並べたチェックリストです。"],
  ["/docs/qa/", "想定問答集", "面談・発表で聞かれそうな質問と答えです。"],
  ["/docs/jfc/", "公庫向け 事業計画書", "融資の申込書類の下書きです（★欄は代表が記入）。"],
];

const TODO = [
  ["2026-12-12", "特定商取引法の書面が、B案の料金構造で専門家に確認されたかを確かめる"],
  ["2026-12-15", "「Orbits」の商標を J-PlatPat で調査する"],
  ["2027-01末", "公庫向け事業計画書の★欄・第5期決算・IBJ分割の契約内容を記入する"],
  ["2027-01", "簡易課税（サービス業＝第5種）と、物件売却の税金（売却益・消費税）を税理士に確認する"],
  ["2027-10まで", "所有物件の売却（査定・仲介・賃借人との契約整理・入金確認）"],
];

export default function Home() {
  const h = headline();
  const years = h.opByYear.map((v, i) => `${i + 1}年目 ${man(v, { sign: true })}万円`).join("／");
  return (
    <>
      <section className="hero">
        <span className="eyebrow">代表のためのまとめ</span>
        <h1>女性限定 婚活サロン Orbits 事業計画</h1>
        <p>
          市場調査・分析・経営指針書・5ヵ年の財務計画を、ひとつのサイトにまとめました。
          数字はすべて財務モデル（Excel）から自動で反映しているので、どのページの数字も一致しています。
        </p>
        <p>
          <strong>ひとことで言うと：</strong>
          会員が積み上がるまでの最初の2年は赤字ですが、{h.firstProfitYear}年目から黒字になり、
          5年間の営業利益の合計は約{man(h.opSum, { sign: true })}万円の計画です。
          融資700万円を受ければ、標準の見込みでは途中でお金が尽きることはありません。
          いちばん気をつけるべきことは「新規入会の数」です。
        </p>
      </section>

      <section className="section" aria-labelledby="kpi-title">
        <h2 id="kpi-title">ひと目でわかる5つの数字</h2>
        <p className="section__lead">標準シナリオ（B案の料金・公庫700万円・2年目から簡易課税）での見込みです。</p>
        <div className="kpis">
          <div className="kpi kpi--good">
            <span className="kpi__label">5年間の営業利益の合計</span>
            <span className="kpi__value">{man(h.opSum, { sign: true })}<small>万円</small></span>
            <span className="kpi__desc">本業で5年間に残るもうけの合計。{years}</span>
          </div>
          <div className="kpi">
            <span className="kpi__label">黒字になる年</span>
            <span className="kpi__value">{h.firstProfitYear}年目<small>（第{h.firstProfitYear + 5}期）</small></span>
            <span className="kpi__desc">2年目は役員報酬が始まるため赤字。会員が増える3年目から黒字に。</span>
          </div>
          <div className="kpi">
            <span className="kpi__label">いちばん少ないときの手元のお金</span>
            <span className="kpi__value">約{man(h.cashMin)}<small>万円</small></span>
            <span className="kpi__desc">融資を受けた後（2年目以降）の月末残高の最小値。0を下回らなければ資金は回ります。</span>
          </div>
          <div className="kpi">
            <span className="kpi__label">元が取れるまで</span>
            <span className="kpi__value">約{h.paybackOpen.toFixed(1)}<small>年</small></span>
            <span className="kpi__desc">本格オープン（2027年2月）から、投じたお金を取り戻すまでの年数。</span>
          </div>
          <div className="kpi kpi--bad">
            <span className="kpi__label">いちばんのリスク</span>
            <span className="kpi__value">{man(h.downsideOpSum, { sign: true })}<small>万円</small></span>
            <span className="kpi__desc">新規入会が全体で3割減った場合の5年累計。{h.downsideTopup > 0 ? `約${man(h.downsideTopup)}万円の追加資金が必要になります。` : `それでも手元のお金は最も少ないときで約${man(h.downsideCashMin)}万円残り、資金は尽きません（物件の売却代金を含む）。`}</span>
          </div>
        </div>
      </section>

      <section className="section">
        <h2>年ごとの売上と営業利益</h2>
        <p className="section__lead">紺の棒が売上、緑・赤の棒が営業利益（赤＝赤字）です。売上が伸びるにつれて利益がプラスに転じていく形が読み取れます。</p>
        <div className="chart-card">
          <AnnualChart years={model.years} revenue={model.annual.revenue} opProfit={model.annual.op_profit} />
        </div>
        <div className="callout callout--note">
          <p className="callout__title">気をつけたい点</p>
          <p>
            会社全体の純資産は{h.equityNegYears.join("・")}年目がマイナス（最大 約{man(h.equityMin)}万円）で、その後プラスに戻る見込みです。
            また、代表の稼働率（使える時間に対する仕事の時間）は2年目に約{pct(h.util2)}・5年目に約{pct(h.util5)}と100%を超えるため、
            2027年7月末（Gate 1）に業務委託の前倒しを判断します。
          </p>
        </div>
      </section>

      <section className="section">
        <h2>お金と会員数の動き</h2>
        <p className="section__lead">左が毎月末の手元のお金、右が会員数の推移です。どちらも財務ダッシュボードでさらに詳しく見られます。</p>
        <ChartGrid ids={["cashMonthly", "members"]} />
      </section>

      <section className="section">
        <h2>売上と費用の中身</h2>
        <p className="section__lead">何でお金をいただき（売上の内訳）、何にお金を使うか（費用の内訳）を年ごとに積み上げています。</p>
        <ChartGrid ids={["revMix", "costMix"]} />
      </section>

      <section className="section">
        <h2>おすすめの読む順番</h2>
        <p className="section__lead">経営の書類に慣れていなくても大丈夫なように、各ページの先頭に「この書類は何か・どう読むか」を載せています。</p>
        <ol className="steps">
          {READ_ORDER.map(([href, title, desc]) => (
            <li key={href}><div><Link href={href}>{title}</Link><p>{desc}</p></div></li>
          ))}
        </ol>
      </section>

      <div className="grid-2">
        <section className="section card">
          <h2 style={{ fontSize: "1.2rem", marginTop: 0 }}>これからの予定と判定ゲート</h2>
          <p className="section__lead" style={{ fontSize: ".9rem" }}>●が判定ゲート（計画どおりか確かめる関所）です。</p>
          <ul className="timeline">
            {TIMELINE.map(([date, title, desc, gate]) => (
              <li key={date} className={gate ? "gate" : undefined}>
                <span className="timeline__date">{date}</span><strong>{title}</strong>
                <span className="timeline__desc">{desc}</span>
              </li>
            ))}
          </ul>
        </section>
        <section className="section card">
          <h2 style={{ fontSize: "1.2rem", marginTop: 0 }}>代表に残っている作業</h2>
          <p className="section__lead" style={{ fontSize: ".9rem" }}>判断が必要なことはすべて決定済みです。残りは確認と記入だけです。</p>
          <ul className="timeline">
            {TODO.map(([date, task]) => (
              <li key={task}><span className="timeline__date">{date}</span><span className="timeline__desc" style={{ color: "var(--ink)" }}>{task}</span></li>
            ))}
          </ul>
          <p style={{ fontSize: ".9rem" }}><Link href="/docs/decisions/">決定事項と残りの作業の詳細 →</Link></p>
        </section>
      </div>
    </>
  );
}
