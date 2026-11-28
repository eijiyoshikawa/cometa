import ChartFigure, { ChartGrid } from "@/components/ChartFigure.jsx";
import Link from "next/link";
import { CHANGE_SECTIONS, KEPT_POINTS } from "@/lib/changes.mjs";
import { renderMarkdownFile } from "@/lib/content.mjs";
import { headline, man, model, pct } from "@/lib/data.mjs";

export const metadata = { title: "原案からの変更点", description: "代表の原案から、何を・なぜ変えたかの一覧" };

const COURSES = [["matsu", "松"], ["take", "竹"], ["ume", "梅"]];
const KIND = {
  changed: { label: "変更", cls: "tag tag--changed" },
  added: { label: "追加", cls: "tag tag--added" },
  kept: { label: "そのまま", cls: "tag tag--kept" },
};

const yen = (v) => `${Math.round(v).toLocaleString("ja-JP")}円`;
const total12 = (p, c) => p[`join_${c}`] + p[`monthly_${c}`] * 12 + p[`seikon_${c}`];

function diff(before, after) {
  const d = after - before;
  if (d === 0) return <span>±0</span>;
  return <span>{d > 0 ? "+" : "−"}{Math.abs(Math.round(d)).toLocaleString("ja-JP")}円</span>;
}

function PriceTable() {
  const { draft, adopted } = model.prices;
  const rows = [
    ["入会時の費用", "join", "原案は「入会金」。現在は「登録料3.3万円＋初期パッケージ」"],
    ["月会費", "monthly", ""],
    ["成婚料", "seikon", ""],
  ];
  return (
    <div className="table-wrap">
      <table className="data-table">
        <thead>
          <tr><th>コース</th><th>項目</th><th className="num">原案</th><th className="num">現在の計画（B案）</th><th className="num">差</th></tr>
        </thead>
        <tbody>
          {COURSES.map(([c, name]) => (
            [...rows.map(([label, key], i) => (
              <tr key={`${c}-${key}`}>
                {i === 0 && <td rowSpan={4} style={{ fontWeight: 700 }}>{name}</td>}
                <td>{label}</td>
                <td className="num">{yen(draft[`${key}_${c}`])}</td>
                <td className="num">{yen(adopted[`${key}_${c}`])}</td>
                <td className="num">{diff(draft[`${key}_${c}`], adopted[`${key}_${c}`])}</td>
              </tr>
            )),
            <tr key={`${c}-total`} style={{ background: "#f8ecef" }}>
              <td><strong>1年在籍して成婚した場合の総額</strong></td>
              <td className="num"><strong>{yen(total12(draft, c))}</strong></td>
              <td className="num"><strong>{yen(total12(adopted, c))}</strong></td>
              <td className="num">{diff(total12(draft, c), total12(adopted, c))}</td>
            </tr>]
          ))}
        </tbody>
      </table>
    </div>
  );
}

function ChangeCards({ rows }) {
  return (
    <div className="change-list">
      {rows.map(([item, before, after, why, when, kind]) => (
        <article className="change-card" key={item}>
          <header className="change-card__head">
            <span className={KIND[kind].cls}>{KIND[kind].label}</span>
            <h3>{item}</h3>
            <span className="change-card__when">根拠：{when}</span>
          </header>
          <div className="change-card__cols">
            <div><p className="change-card__label">原案</p><p>{before}</p></div>
            <div className="change-card__arrow" aria-hidden="true">→</div>
            <div><p className="change-card__label">現在の計画</p><p>{after}</p></div>
          </div>
          <p className="change-card__why"><strong>理由：</strong>{why}</p>
        </article>
      ))}
    </div>
  );
}

export default function Changes() {
  const h = headline();
  const { draft, adopted } = model.prices;
  const caseA = model.sensitivity.find((c) => c.label.startsWith("価格ケースA")) ?? {};
  const original = renderMarkdownFile("docs/00_inputs/representative_draft_plan.md");
  return (
    <>
      <div className="page-head">
        <span className="eyebrow">はじめに</span>
        <h1>原案からの変更点</h1>
        <p className="lead">代表の原案（2026年11月26日受領）から、何を・なぜ変えたかの一覧です。変えなかった点も載せています。</p>
      </div>

      <section className="intro-card" aria-label="このページについて">
        <dl>
          <dt>このページは何？</dt>
          <dd>原案と現在の計画を項目ごとに並べ、変えた理由と、いつ決めたか（質問の番号）をまとめたものです。</dd>
          <dt>何のため？</dt>
          <dd>「なぜ原案から変わったのか」を、代表ご自身が説明できるようにするためです。経営者団体や金融機関で「最初の案からどう考えが変わったか」を聞かれたときにも使えます。</dd>
          <dt>読み方</dt>
          <dd>
            <ol>
              <li>まず「ひと目でわかる違い」で全体をつかんでください。</li>
              <li>表の左端の色ラベルは、<span className="tag tag--changed">変更</span>＝原案から変えたもの、<span className="tag tag--added">追加</span>＝原案になかったもの、<span className="tag tag--kept">そのまま</span>＝原案どおり、です。</li>
              <li>「決めた時・根拠」の Q〇・D〇 は、<Link href="/docs/questions/">質問と回答の記録</Link>・<Link href="/docs/decisions/">判断・記入事項</Link>の番号です。</li>
            </ol>
          </dd>
        </dl>
      </section>

      <section className="section">
        <h2>ひと目でわかる違い</h2>
        <div className="kpis">
          <div className="kpi">
            <span className="kpi__label">料金の形</span>
            <span className="kpi__value" style={{ fontSize: "1.2rem" }}>入会金 → 登録料＋初期パッケージ</span>
            <span className="kpi__desc">何にいくら払うのかを明示し、中途解約のときの精算をわかりやすくしました。</span>
          </div>
          <div className="kpi">
            <span className="kpi__label">成婚料</span>
            <span className="kpi__value">{man(draft.seikon_matsu)}万 → {man(adopted.seikon_matsu)}<small>万円</small></span>
            <span className="kpi__desc">関西のIBJ加盟店でいちばん多い金額にそろえ、全コース一律に。</span>
          </div>
          <div className="kpi kpi--good">
            <span className="kpi__label">5年間の営業利益の合計</span>
            <span className="kpi__value">{man(caseA.op_sum, { sign: true })} → {man(h.opSum, { sign: true })}<small>万円</small></span>
            <span className="kpi__desc">原案の料金のまま計算した場合と、現在の計画の比較（他の前提は同じ）。</span>
          </div>
          <div className="kpi">
            <span className="kpi__label">新しく加えた仕組み</span>
            <span className="kpi__value" style={{ fontSize: "1.2rem" }}>判定ゲート・撤退基準</span>
            <span className="kpi__desc">うまくいかなかったときに、いつ・何を見て・どう動くかを決めました。</span>
          </div>
        </div>
        <ChartFigure id="priceCases" />
      </section>

      <section className="section">
        <h2>1. 料金</h2>
        <p className="section__lead">
          金額はすべて税込です（原案も税込として扱っています。Q9）。「1年在籍して成婚した場合の総額」＝入会時の費用＋月会費12ヶ月分＋成婚料。
          関西のIBJ加盟店の12ヶ月総額の中央値は約43万円です（調査02）。
        </p>
        <ChartGrid ids={["priceCompare12m", "priceComponents"]} />
        <div style={{ height: 16 }} />
        <PriceTable />
        <div className="callout callout--note">
          <p className="callout__title">料金を変えた理由（Q10・Q14 で代表が決定）</p>
          <p>
            <strong>① 入会金を「登録料＋初期パッケージ」に分けた</strong>：結婚相談所は特定商取引法の対象で、途中で解約した人には、まだ提供していないサービスの分を返す必要があります。
            「入会金は返しません」という約束は無効です。原案のように入会金が大きいと、何の対価かがはっきりしないため、多くを返すことになりかねません。
            そこで、何にいくら払うのか（撮影・診断・買物同行など）を明示し、クーリング・オフ（8日間）が過ぎてから提供する形にしました。
            計画上の返金率の前提は、原案の{pct(draft.refund_rate)}から{pct(adopted.refund_rate)}に下がります。
          </p>
          <p>
            <strong>② 成婚料を22万円にそろえた</strong>：関西のIBJ加盟店53社のうち29社が22万円で、いちばん多い金額です。
          </p>
          <p>
            <strong>③ 月会費を見直した</strong>：松・竹は、入会時の費用を下げたぶん毎月の収入を安定させるため、月会費を上げました。梅は、オンライン中心で始めやすいコースとして、代表の判断で税抜4,500円（税込4,950円）にしました（2026年11月28日。当初案の7,700円から変更）。関西の相場（月1.2万円前後）よりかなり安く、価格の安い層の受け皿になります。
          </p>
          <p>
            <strong>結果</strong>：お客様が1年で払う総額は、松が約{man(total12(adopted, "matsu") - total12(draft, "matsu"), { sign: true, digits: 1 })}万円、竹が約{man(total12(adopted, "take") - total12(draft, "take"), { sign: true, digits: 1 })}万円、梅が約{man(total12(adopted, "ume") - total12(draft, "ume"), { sign: true, digits: 1 })}万円の変化です。
            竹は関西の中央値（約43万円）の近く、松は外見のフルサポート込みの上位価格帯（競合のいない50〜70万円帯）、梅は40万円未満に収まっています。
            一方、事業の5年間の営業利益は、原案の料金だと約{man(caseA.op_sum, { sign: true })}万円、現在の計画だと約{man(h.opSum, { sign: true })}万円です（他の前提は同じ）。
          </p>
        </div>
      </section>

      {CHANGE_SECTIONS.map((s, i) => (
        <section className="section" key={s.id}>
          <h2>{i + 2}. {s.title}</h2>
          <p className="section__lead">{s.lead}</p>
          <ChangeCards rows={s.rows} />
        </section>
      ))}

      <section className="section">
        <h2>{CHANGE_SECTIONS.length + 2}. 原案のまま生かしたこと</h2>
        <p className="section__lead">原案の考え方の中心は、そのまま計画の柱にしています。</p>
        <ul className="checklist">
          {KEPT_POINTS.map((p) => <li key={p}>{p}</li>)}
        </ul>
      </section>

      <section className="section">
        <h2>{CHANGE_SECTIONS.length + 3}. 原案（原文）</h2>
        <p className="section__lead">代表からいただいた原案を、そのまま載せています（編集していません）。</p>
        <details className="toc-mobile" style={{ display: "block" }}>
          <summary>原案の原文を開く</summary>
          <div className="prose" style={{ padding: "8px 16px" }} dangerouslySetInnerHTML={{ __html: original.html }} />
        </details>
        <p style={{ fontSize: ".9rem", marginTop: 16 }}>
          原案を詳しく点検した記録は <Link href="/docs/review-da/">批判的レビュー（原案）</Link>、料金案の比較は <Link href="/docs/frameworks/">事業分析フレームワーク17</Link> にあります。
        </p>
      </section>
    </>
  );
}
