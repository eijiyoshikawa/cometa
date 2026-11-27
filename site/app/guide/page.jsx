import ChartFigure, { ChartGrid } from "@/components/ChartFigure.jsx";
import Link from "next/link";
import { GLOSSARY } from "@/lib/glossary.mjs";
import { headline, man, model } from "@/lib/data.mjs";

export const metadata = { title: "経営計画書の読み方・用語集" };

export default function Guide() {
  const h = headline();
  const a = model.annual;
  return (
    <div className="prose">
      <div className="page-head">
        <span className="eyebrow">はじめに</span>
        <h1>経営計画書の読み方・用語集</h1>
        <p className="lead">経営の書類を初めて読む方のためのガイドです。むずかしい言葉は、ページの最後の用語集にまとめています。</p>
      </div>

      <h2 id="what">1. 経営計画書とは</h2>
      <p>
        経営計画書は、旅にたとえると<strong>「地図」と「コンパス」</strong>です。
        コンパス（理念・ビジョン）が「どちらへ進むか」を示し、地図（方針・計画）が「どの道を通って、いつまでにどこへ着くか」を示します。
      </p>
      <p>このサイトにある計画書は、使い道ごとに4つあります。</p>
      <div className="table-wrap">
        <table>
          <thead><tr><th>書類</th><th>だれに見せる</th><th>何に使う</th></tr></thead>
          <tbody>
            <tr><td><Link href="/docs/policy/">経営指針書</Link></td><td>経営者団体・自分自身</td><td>理念と方針の発表、毎月の振り返りのものさし</td></tr>
            <tr><td><Link href="/docs/jfc/">公庫向け 事業計画書</Link></td><td>日本政策金融公庫</td><td>融資（700万円）の申込</td></tr>
            <tr><td><Link href="/docs/qa/">想定問答集</Link></td><td>自分自身（準備用）</td><td>面談・発表で聞かれることへの準備</td></tr>
            <tr><td><Link href="/docs/launch/">開業アクションプラン</Link></td><td>自分自身・協力者</td><td>やることと期限の管理</td></tr>
          </tbody>
        </table>
      </div>

      <h2 id="three">2. お金の3つの表</h2>
      <p>会社のお金は、次の3つの表で見ます。どれも「財務モデル（Excel）」の中に入っています。</p>
      <div className="three-tables">
        <div className="card">
          <h3><span className="badge">PL</span>損益計算書</h3>
          <p><strong>1年間の成績表</strong>。売上 − 費用 ＝ 利益。「もうかったか」がわかります。</p>
        </div>
        <div className="card">
          <h3><span className="badge">BS</span>貸借対照表</h3>
          <p><strong>ある日の財産の一覧</strong>。持っているもの ＝ 借りているもの ＋ 自分のもの。「体力があるか」がわかります。</p>
        </div>
        <div className="card">
          <h3><span className="badge">CF</span>キャッシュフロー計算書</h3>
          <p><strong>お金の出入りの記録</strong>。「実際にお金が増えたか減ったか」がわかります。</p>
        </div>
      </div>
      <div className="callout callout--warn">
        <p className="callout__title">利益とお金は一致しません</p>
        <p>
          たとえば1年目は、IBJの加盟金275万円を払っても、費用にするのは5年に分けて1年あたり55万円だけです（償却）。
          反対に、借りたお金は利益ではありませんが、手元のお金は増えます。
          だから「利益の計画（PL）」と「お金の計画（資金繰り表）」の両方を見る必要があります。
          利益が出ていてもお金が尽きると会社は続けられません（黒字倒産）。
        </p>
      </div>
      <ChartFigure id="profitVsCash" />

      <h2 id="monthly">3. 毎月使う3つの表</h2>
      <ul>
        <li><strong>試算表</strong>：毎月の会計の集計表（その月までの PL と BS）。税理士から毎月受け取り、計画と比べます。</li>
        <li><strong>資金繰り表</strong>：毎月の入金・出金と月末残高の予定表。お金が尽きないかを見ます。財務ダッシュボードの「手元のお金」のグラフがこれです。</li>
        <li><strong>借入返済表</strong>：借入の返済スケジュール。公庫の借入は2年間の据置（利息のみ）のあと、2029年5月から元金の返済が始まります。</li>
      </ul>

      <h2 id="steps">4. この計画の数字は、5つのステップで読めます</h2>
      <ol>
        <li>
          <strong>売上はどう作られるか</strong>：
          売上 ＝ 新規入会 × 初期費用 ＋ 在籍会員 × 月会費 ＋ 成婚 × 成婚料（22万円）。
          つまり「入会する人数」と「在籍する人数」が売上を決めます。5年目の在籍会員は約{Math.round(a.members[4])}名の計画です。
        </li>
        <li>
          <strong>大きな費用は3つ</strong>：役員報酬（2年目から月35万円）、IBJへの支払い（月会費・会員費）、広告費。
          売上に比例する費用（原価）は売上の15〜18%ほどと小さく、固定費が中心の事業です。
        </li>
        <li>
          <strong>利益の流れ</strong>：1年目は開業準備で赤字、2年目は役員報酬が始まるため赤字、会員が積み上がる{h.firstProfitYear}年目から黒字です。
          5年間の営業利益の合計は約{man(h.opSum, { sign: true })}万円。
        </li>
        <li>
          <strong>手元のお金</strong>：赤字の期間は、自己資金200万円と公庫の融資700万円、2027年10月までに売却する所有物件の代金（約500万円）でまかないます。売却までは物件の家賃（維持費を引いて月10万円）も入ります。
          融資後の月末残高は最も少ないときでも約{man(h.cashMin)}万円で、途中でお金が尽きない計画です。
        </li>
        <li>
          <strong>リスク</strong>：結果をいちばん大きく動かすのは「新規入会の数」です。
          入会が全体で3割減ると5年累計は約{man(h.downsideOpSum, { sign: true })}万円になります。
          だからこそ、判定ゲートで入会のペースを確かめる仕組みにしています。
        </li>
      </ol>
      <p>ステップ1〜3をグラフにすると、次のようになります。</p>
      <ChartGrid ids={["revMix", "costMix"]} />
      <div style={{ height: 16 }} />
      <ChartGrid ids={["bep", "sensitivity"]} />

      <h2 id="lenders">5. 金融機関・経営者団体が見るポイント</h2>
      <div className="table-wrap">
        <table>
          <thead><tr><th>見られること</th><th>このサイトのどこで答えているか</th></tr></thead>
          <tbody>
            <tr><td>なぜあなたがこの事業をするのか（動機・経験）</td><td><Link href="/docs/policy/">経営指針書</Link> 1章、<Link href="/docs/qa/">想定問答集</Link> A</td></tr>
            <tr><td>お客様は本当にいるか（市場の根拠）</td><td><Link href="/docs/research-01/">市場マクロ調査</Link>、<Link href="/docs/research-02/">競合・料金調査</Link></td></tr>
            <tr><td>借りたお金を返せるか（返済の原資）</td><td><Link href="/docs/financial/">財務分析10</Link> 5章、<Link href="/docs/qa/">想定問答集</Link> D</td></tr>
            <tr><td>計画が外れたらどうするか</td><td><Link href="/docs/financial/">財務分析10</Link> 10章、<Link href="/docs/policy/">経営指針書</Link> 7章</td></tr>
            <tr><td>数字に一貫性があるか</td><td>すべての数字は財務モデルから自動で作っているので一致しています</td></tr>
          </tbody>
        </table>
      </div>

      <h2 id="notation">6. 表記のルール</h2>
      <ul>
        <li><strong>年度</strong>：11月1日〜翌年10月31日が1期です。1年目＝第6期（2026年11月〜2027年10月）、5年目＝第10期。</li>
        <li><strong>金額</strong>：表やグラフは「万円」で、消費税込み（税込経理）です。マイナスは赤字・減少を表します。</li>
        <li><strong>【仮】</strong>：実績が出たら置き換える仮の数字です。置き換える時期は<Link href="/docs/launch/">開業アクションプラン</Link>の最後にあります。</li>
        <li><strong>★</strong>：代表ご自身が記入する欄です。</li>
        <li><strong>（事実）（推計）（仮説）</strong>：裏付けの強さです。事実＝公的統計などの裏付けあり、推計＝データからの計算、仮説＝これから確かめる見立て。</li>
        <li><strong>［…］</strong>：根拠となる資料の場所です（例：［research/02 §5-4］＝競合調査の5-4節）。</li>
      </ul>

      <h2 id="glossary">7. 用語集</h2>
      <div className="glossary">
        {GLOSSARY.map(([group, terms]) => (
          <div className="glossary-group" key={group}>
            <h3>{group}</h3>
            <dl>
              {terms.map(([term, desc]) => (
                <div key={term}><dt>{term}</dt><dd>{desc}</dd></div>
              ))}
            </dl>
          </div>
        ))}
      </div>
    </div>
  );
}
