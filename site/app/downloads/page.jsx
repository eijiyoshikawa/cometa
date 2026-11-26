import fs from "node:fs";
import path from "node:path";

export const metadata = { title: "ダウンロード" };

const MAIN = [
  ["orbits_financial_model.xlsx", "財務モデル（Excel）", "前提条件・会員推移・月次の損益／資金繰り／試算表・5ヵ年計画・経営指標・損益分岐・借入返済表・予実管理・感度分析の15シート。前提を変えると全シートが再計算されます。Google スプレッドシートでも開けます。"],
  ["management_policy.docx", "経営指針書（Word・印刷用）", "経営者団体での発表や印刷に。"],
  ["jfc_business_plan.docx", "公庫向け 事業計画書（Word）", "公庫の様式に書き写すための下書き。★欄は代表が記入。"],
  ["qa_for_reviews.docx", "想定問答集（Word・印刷用）", "面談前の練習用に。"],
  ["orbits_market_research.xlsx", "市場調査データ集（Excel）", "市場統計・競合112プランの料金・法務チェック・コスト・資金調達・顧客インサイト。全行に出典付き。"],
];

const CSV_NOTES = {
  "01": "5ヵ年計画（損益・キャッシュフロー・貸借対照表）",
  "02": "経営指標（収益性・安全性・投資採算など）",
  "03": "損益分岐",
  "04": "月次の損益計画",
  "05": "月次の資金繰り表・キャッシュフロー計算書",
  "06": "月次の試算表（貸借対照表＋累計損益）",
  "07": "会員推移",
  "08": "借入返済表",
  "09": "ユニットエコノミクス（会員1人あたりの採算）",
  "10": "感度分析（前提を変えたときの結果）",
  "11": "前提条件の一覧",
};

function listCsv() {
  const dir = path.resolve(process.cwd(), "..", "finance", "exports");
  return fs.existsSync(dir) ? fs.readdirSync(dir).filter((f) => f.endsWith(".csv")).sort() : [];
}

const href = (f) => `/files/${encodeURIComponent(f)}`;

export default function Downloads() {
  return (
    <>
      <div className="page-head">
        <span className="eyebrow">ファイル</span>
        <h1>ダウンロード</h1>
        <p className="lead">計画書と財務書類の元ファイルです。スプレッドシートに取り込むときは、Excel ファイルを Google ドライブにアップロードして「Google スプレッドシートで開く」を選んでください。</p>
      </div>
      <section className="section">
        <h2>主なファイル</h2>
        <div className="doc-grid">
          {MAIN.map(([file, title, desc]) => (
            <a key={file} href={href(file)} className="doc-tile" download><strong>{title}</strong><span>{desc}</span></a>
          ))}
        </div>
      </section>
      <section className="section">
        <h2>CSV（表ごとのデータ）</h2>
        <p className="section__lead">財務モデルの各シートを表ごとに書き出したものです（UTF-8）。ほかの表計算ソフトに取り込むときに使います。</p>
        <div className="table-wrap">
          <table className="data-table">
            <thead><tr><th>ファイル</th><th>内容</th></tr></thead>
            <tbody>
              {listCsv().map((f) => (
                <tr key={f}><td><a href={href(f)} download>{f}</a></td><td>{CSV_NOTES[f.slice(0, 2)] ?? ""}</td></tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </>
  );
}
