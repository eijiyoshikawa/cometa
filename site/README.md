# Orbits 事業計画サイト（代表向け）

株式会社Cometa「女性限定 婚活サロン Orbits」の計画書・分析・財務書類を、代表が見やすいようにまとめた静的サイトです。
経営の書類に慣れていない方向けに、各ページの先頭に「この書類は何か・何のためか・読み方」、各章の前に「この章でわかること」を入れています。

## 公開URL
- 本番：https://cometa-orbits-plan.vercel.app/
- Vercel：チーム「eijiyoshikawa's projects」のプロジェクト `cometa-orbits-plan`（Root Directory `site`、GitHub `eijiyoshikawa/cometa` と連携）

## 仕組み
- **Next.js（静的書き出し）**。ビルド時にリポジトリの `plan/` `analysis/` `research/` `questions/` の Markdown を読み込み、HTML にします。文書を直せばサイトも自動で直ります。
- グラフの数値は `site/data/model.json`（`finance/model/export_site.py` が財務モデルから書き出す）を使います。
- ダウンロード用の xlsx / docx / csv は、ビルド時に `scripts/copy-files.mjs` が `public/files/` へコピーします。
- Vercel の Git 連携で、`main` へのマージ（push）時に自動で本番に反映されます。**空コミットでの再デプロイは禁止**（agents リポジトリの恒久ルール）。再デプロイは Vercel のダッシュボードか Deploy Hook で行います。
- 公開範囲：URL を知っている人は閲覧可（代表決定）。検索エンジンには載せない設定（`robots.txt`・`X-Robots-Tag: noindex`・meta robots）。

## 数字や文書を更新したとき
```bash
cd finance/model
python3 build_model.py && python3 sensitivity.py && python3 report.py && python3 export_csv.py   # export_csv.py が site/data/model.json も更新
```
その後コミットして `main` にマージすれば、サイトに反映されます。

## 説明文の場所
| 内容 | ファイル |
|------|---------|
| 各書類の「この書類は何？／何のため？／読み方」と各章の補足 | `lib/docs.mjs` |
| 用語集 | `lib/glossary.mjs` |
| 読み方ガイド | `app/guide/page.jsx` |
| ホーム・財務ダッシュボードの説明 | `app/page.jsx`・`app/finance/page.jsx` |
| グラフ（データ・タイトル・「見方」） | `lib/charts.mjs`（財務モデルの `data/model.json` と `research/data/*.csv` から作成）。部品は `components/GenericChart.jsx` |
| 書類のどの章にどのグラフを出すか | `lib/docs.mjs` の `charts`（章番号 → グラフID。`_top` はページ先頭の「グラフで見る要点」） |

## ローカルで確認
```bash
cd site
npm install
npm run build        # out/ に静的ファイルを出力
node scripts/check-charts.mjs   # 全グラフのデータが空・NaN でないかを確認
```

## デザイン
社内デフォルトの feer（`/design-md/feer/DESIGN.md`）の ink / cream / surface とイージング（`cubic-bezier(.4,0,.2,1)`）を使用。
`design_baseline.deviation_reason`：アクセント色は女性向け B2C ブランドに合わせて feer の orange からローズ（#a8475f）に変更。
モーションはホバー時の色・位置の変化のみ（300ms）で、`prefers-reduced-motion: reduce` では無効化。
