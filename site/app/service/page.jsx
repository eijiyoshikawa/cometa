import Link from "next/link";
import ChartFigure, { ChartGrid } from "@/components/ChartFigure.jsx";
import { COMMON_RULES, COURSES, FEATURES, FLOW, UNDECIDED } from "@/lib/service.mjs";
import { man, model, pct, sum } from "@/lib/data.mjs";

export const metadata = { title: "事業の内容と料金プラン", description: "Orbits のサービス内容・料金プラン・入会から成婚までの流れ" };

const yen = (v) => `${Math.round(v).toLocaleString("ja-JP")}円`;
const exTax = (v) => `税抜 ${Math.round(v / 1.1).toLocaleString("ja-JP")}円`; // prices are tax-inclusive (10%)
const REGISTRATION = 33000; // 登録料（全コース共通・税込）

function PlanCard({ c, p, cap }) {
  const join = p[`join_${c.key}`];
  const monthly = p[`monthly_${c.key}`];
  const seikon = p[`seikon_${c.key}`];
  const total = join + monthly * 12 + seikon;
  return (
    <article className={`plan plan--${c.color}`}>
      <header className="plan__head">
        <p className="plan__name">{c.name}コース</p>
        <p className="plan__tagline">{c.tagline}</p>
      </header>
      <div className="plan__body">
        <dl className="plan__prices">
          <div><dt>入会時の費用</dt><dd><strong>{yen(join)}</strong><span>（{exTax(join)}）登録料 {yen(REGISTRATION)}＋{c.packageName} {yen(join - REGISTRATION)}</span></dd></div>
          <div><dt>月会費</dt><dd><strong>{yen(monthly)}</strong><span>（{exTax(monthly)}）</span></dd></div>
          <div><dt>成婚料</dt><dd><strong>{yen(seikon)}</strong><span>（{exTax(seikon)}）</span></dd></div>
          <div className="plan__total"><dt>1年活動して成婚した場合の総額</dt><dd><strong>約{man(total, { digits: 1 })}万円</strong></dd></div>
        </dl>
        <p className="plan__label">含まれるサービス</p>
        <ul className="plan__list">{c.includes.map((x) => <li key={x}>{x}</li>)}</ul>
        <p className="plan__meta"><strong>お見合いの申込：</strong>{c.omiai}</p>
        {c.key === "matsu" && <p className="plan__meta"><strong>定員：</strong>同時に在籍できるのは{cap}名まで</p>}
        <p className="plan__for"><strong>こんな方に：</strong>{c.forWhom}</p>
      </div>
    </article>
  );
}

export default function Service() {
  const p = model.prices.adopted;
  const s = model.prices.service;
  const a = model.annual;
  const new5 = { matsu: sum(a.new_matsu, 0, 5), take: sum(a.new_take, 0, 5), ume: sum(a.new_ume, 0, 5) };
  const newTotal = new5.matsu + new5.take + new5.ume;
  return (
    <>
      <div className="page-head">
        <span className="eyebrow">はじめに</span>
        <h1>事業の内容と料金プラン</h1>
        <p className="lead">女性限定 婚活サロン Orbits が「誰に・何を・いくらで」提供するかをまとめたページです。料金は計画で採用したB案（税込）です。</p>
      </div>

      <section className="intro-card" aria-label="このページについて">
        <dl>
          <dt>このページは何？</dt>
          <dd>サービスの中身・3つのコースの料金と内容・入会から成婚までの流れ・全コース共通のルールを1ページにまとめたものです。</dd>
          <dt>何のため？</dt>
          <dd>HP・料金表・契約書面・事前相談の説明を作るときの“元”になります。経営者団体や公庫で「どんな事業か」を説明するときにも使えます。</dd>
          <dt>読み方</dt>
          <dd>
            <ol>
              <li>まず「Orbits とは」で事業の全体像をつかんでください。</li>
              <li>料金プランのカードとコースの比較表で、3つのコースの違いを確認します。</li>
              <li>最後の「まだ決めていない運用ルール」は、契約書面に書く前に決める必要がある項目です。</li>
            </ol>
          </dd>
        </dl>
      </section>

      <section className="section">
        <h2>1. Orbits とは</h2>
        <div className="kpis">
          <div className="kpi"><span className="kpi__label">どんなサロン？</span><span className="kpi__value" style={{ fontSize: "1.15rem" }}>女性限定の結婚相談所</span><span className="kpi__desc">IBJ（日本結婚相談所連盟）に加盟。女性カウンセラー（代表）が入会から成婚まで伴走します。</span></div>
          <div className="kpi"><span className="kpi__label">いちばんの特長</span><span className="kpi__value" style={{ fontSize: "1.15rem" }}>外見 × 心の伴走</span><span className="kpi__desc">イメージコンサルタントの代表が、外見を整えることと、信頼できる相手と出会うことの両方を支えます。</span></div>
          <div className="kpi"><span className="kpi__label">お客様</span><span className="kpi__value" style={{ fontSize: "1.15rem" }}>25歳以上の女性</span><span className="kpi__desc">中心は33〜42歳の働く女性。年齢の上限なし・再婚の方も歓迎。</span></div>
          <div className="kpi"><span className="kpi__label">相談の場所</span><span className="kpi__value" style={{ fontSize: "1.15rem" }}>関西7エリア＋オンライン</span><span className="kpi__desc">大阪（梅田・心斎橋・天王寺）・京都（河原町・烏丸）・兵庫（西宮・三宮）の個室で対面。オンラインは全国。</span></div>
        </div>
        <div className="callout callout--note">
          <p className="callout__title">他の相談所との違い</p>
          <p>
            関西の相談所の1年の総額は40万円前後が中心で、診断・撮影・買物同行まで外見のサポートを一通り含むところは少数です。
            Orbits は、診断・撮影・買物同行までの外見プロデュースを料金に含めた「松」を用意し、関西にほとんどない価格帯（50〜70万円）で勝負します。
            女性が相談所を選ぶときに最も重視するのは「信頼・安心」と「カウンセラーとの相性」で、代表本人の体験と人柄で選ばれることをめざします。
          </p>
        </div>
      </section>

      <section className="section">
        <h2>2. 料金プラン（税込・カッコ内は税抜）</h2>
        <p className="section__lead">3コースとも、入会時の費用は「登録料（3.3万円）＋何に使うかを明示した初期パッケージ」に分けています。成婚料は全コース一律です。</p>
        <div className="plans">
          {COURSES.map((c) => <PlanCard key={c.key} c={c} p={p} cap={s.matsu_cap} />)}
        </div>
        <p style={{ fontSize: ".85rem", color: "var(--muted)", marginTop: 10 }}>
          ※ お見合い料はかかりません（計画上の前提）。「1年活動して成婚した場合の総額」＝入会時の費用＋月会費12ヶ月分＋成婚料。実際の活動期間は人によって異なります。
        </p>
      </section>

      <section className="section">
        <h2>3. コースの比較</h2>
        <div className="table-wrap">
          <table className="data-table">
            <thead><tr><th>項目</th>{COURSES.map((c) => <th key={c.key}>{c.name}</th>)}</tr></thead>
            <tbody>
              <tr><td>入会時の費用</td>{COURSES.map((c) => <td key={c.key}>{yen(p[`join_${c.key}`])}</td>)}</tr>
              <tr><td>月会費</td>{COURSES.map((c) => <td key={c.key}>{yen(p[`monthly_${c.key}`])}</td>)}</tr>
              <tr><td>成婚料</td>{COURSES.map((c) => <td key={c.key}>{yen(p[`seikon_${c.key}`])}</td>)}</tr>
              {FEATURES.map(([label, ...vals]) => (
                <tr key={label}><td>{label}</td>{vals.map((v, i) => <td key={i}>{label === "同時に在籍できる人数" && i === 0 ? `${s.matsu_cap}名まで（超えたら竹で入会し、空きが出たら申込順に移行）` : v}</td>)}</tr>
              ))}
              <tr><td>計画上の入会の割合（5年間）</td>{COURSES.map((c) => <td key={c.key}>約{pct(new5[c.key] / newTotal)}</td>)}</tr>
            </tbody>
          </table>
        </div>
        <ChartGrid ids={["planTotals", "competitorScatter"]} />
      </section>

      <section className="section">
        <h2>4. 入会から成婚までの流れ</h2>
        <ol className="steps">
          {FLOW.map(([title, desc, when]) => (
            <li key={title}><div><strong>{title}</strong>{when && <span className="badge" style={{ marginLeft: 8 }}>{when}</span>}<p>{desc}</p></div></li>
          ))}
        </ol>
      </section>

      <section className="section">
        <h2>5. 全コース共通のルール</h2>
        <div className="table-wrap">
          <table className="data-table">
            <tbody>{COMMON_RULES.map(([k, v]) => <tr key={k}><th style={{ width: "11em" }}>{k}</th><td>{v}</td></tr>)}</tbody>
          </table>
        </div>
      </section>

      <section className="section">
        <h2>6. 事業の仕組み（お金の流れ）</h2>
        <p className="section__lead">
          売上は「入会時の費用」「月会費」「成婚料」の3つです。会員が積み上がるほど月会費が増え、成婚が増えると成婚料も増えます。
          主な費用は、代表の役員報酬（2年目から）、IBJへの支払い（月会費・会員ごとの費用）、松の撮影費、個室の利用料、広告費です。
          IBJに加盟しているので、Orbits の会員はIBJの全国の会員（男性を含む約11万人）とお見合いできます。
        </p>
        <ChartGrid ids={["revMix", "courseMix"]} />
      </section>

      <section className="section">
        <h2>7. まだ決めていない運用ルール</h2>
        <p className="section__lead">契約書面・会員規約に書く必要があるため、決める項目です（入会の受付は2026年12月16日から）。</p>
        <div className="table-wrap">
          <table className="data-table">
            <thead><tr><th>項目</th><th>決めること</th><th>根拠・参照</th></tr></thead>
            <tbody>{UNDECIDED.map(([k, v, r]) => <tr key={k}><td><strong>{k}</strong></td><td>{v}</td><td>{r}</td></tr>)}</tbody>
          </table>
        </div>
        <p style={{ fontSize: ".9rem" }}>
          原案からどう変えたかは <Link href="/changes/">原案からの変更点</Link>、料金を決めた根拠は <Link href="/docs/research-02/">競合・料金調査</Link> にあります。
        </p>
      </section>
    </>
  );
}
