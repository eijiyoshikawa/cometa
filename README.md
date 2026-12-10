# 株式会社Cometa 事業計画 — 女性限定 婚活サロン Orbits

| 項目 | 内容 |
|------|------|
| 事業 | 結婚相談所（IBJ 加盟）＋イメージコンサルティング |
| ブランド | 女性限定 婚活サロン Orbits |
| 開業 | 2026年12月16日 リリース（HP・SNS・無料の事前相談・入会の受付・大阪での対面のご相談）／2027年2月1日ごろ 本格オープン（広告など）。入会と対面は 2026-12-08 の代表の回答で 12/16 からに変更（財務モデルは2月からのまま【要見直し】） |
| 対面拠点 | 大阪（梅田・心斎橋・天王寺）のみ（2026-12-10 に京都・兵庫をやめた） |
| オンライン | 全国対応 |
| 対象 | 25歳以上の女性 |
| 会計期間 | 11/1〜10/31 |

## まず読むもの
**引き継ぎメモ（作ったもの・決まったこと・残作業・更新手順のまとめ）** → [docs/handoff_2026-11-29.md](docs/handoff_2026-11-29.md)

**代表向けの閲覧サイト**（グラフと、初めての方向けの解説つき）→ https://cometa-orbits-plan.vercel.app/ （ソースは `site/`）

1. **経営指針書（第6期・5ヵ年計画 第6〜10期）** → [plan/management_policy.md](plan/management_policy.md)（印刷用 [docx](plan/management_policy.docx)）
2. **開業アクションプラン（12/16 リリース〜本格オープン〜判定ゲート）** → [plan/launch_plan.md](plan/launch_plan.md)
3. **想定問答集（経営者団体・金融機関）** → [plan/qa_for_reviews.md](plan/qa_for_reviews.md)（[docx](plan/qa_for_reviews.docx)）
4. **公庫 融資申込用 事業計画書（下書き）** → [plan/jfc_business_plan.md](plan/jfc_business_plan.md)（[docx](plan/jfc_business_plan.docx)）
5. **財務分析10（自動生成）** → [analysis/financial_analysis.md](analysis/financial_analysis.md)
6. **事業分析フレームワーク17（SWOT〜撤退基準）** → [analysis/business_frameworks.md](analysis/business_frameworks.md)
7. **代表の判断・記入が必要な事項（最終まとめ）** → [questions/2026-11-26_final_decisions.md](questions/2026-11-26_final_decisions.md)
8. 代表への確認事項（回答記録） → [questions/2026-11-26_questions.md](questions/2026-11-26_questions.md)
9. 独立レビュー → [analysis/devils_advocate_review.md](analysis/devils_advocate_review.md)・[analysis/review_2026-11-26_plan_docs.md](analysis/review_2026-11-26_plan_docs.md)（第10章に対応状況）・一次資料での数値照合 [research/verification_2026-11-26.md](research/verification_2026-11-26.md)
10. **初回面談の営業資料（本編15枚＋よくあるご質問28枚・トーク台本つき）** → Slides https://claude.ai/artifact/Vn9iMhLxgRrJmeZeKuwG9j／PowerPoint版 [sales/first_consultation_deck.pptx](sales/first_consultation_deck.pptx)（Googleスライドへの取り込み用。スピーカーノート・ページ内リンクつき）／文字と台本の控え [sales/first_consultation_deck.md](sales/first_consultation_deck.md)

## スプレッドシート（別の Google アカウントへ取り込む用）
連携中の Google アカウントには書き込んでいません。以下の `.xlsx` を、置きたいアカウントの Google ドライブにアップロード →「Google スプレッドシートで開く」で取り込めます。

| ファイル | 内容 |
|---------|------|
| [finance/orbits_financial_model.xlsx](finance/orbits_financial_model.xlsx) | 財務モデル（前提条件・会員推移・月次PL/CF/試算表・5ヵ年計画・経営指標・損益分岐・ユニットエコノミクス・借入返済表・予実管理・感度分析）。前提を変えると全シートが再計算 |
| [research/orbits_market_research.xlsx](research/orbits_market_research.xlsx) | 市場調査データ集（市場マクロ・関西競合112プラン・法務チェック・コスト・資金調達・顧客インサイト。全行に出典・確信度） |
| `research/data/*.csv` | 上記の元データ（UTF-8） |
| `finance/exports/*.csv` | 財務モデルの各シート（5ヵ年計画・経営指標・損益分岐・月次PL・資金繰り表/CF計算書・試算表・会員推移・借入返済表・ユニットエコノミクス・感度分析・前提条件）を値でCSV化（UTF-8 BOM付き） |

## 進め方（段階）

| Phase | 内容 | 主担当エージェント | 状態 |
|-------|------|------------------|------|
| 0 | 原資料・前提条件の保存 | COO | 完了 |
| 1 | 市場調査（マクロ／競合・価格／法規制・IBJ規約／コスト・資金調達／顧客・アナロジー） | Market Researcher / Marketing Analyst / Legal / Finance+Subsidy Scout / Analogy Finder | 完了（一次資料の追加照合は継続） |
| 2 | 分析（フレームワーク17・財務分析10・原案レビュー） | Strategist / Finance / Data Analyst / Devil's Advocate | 第1版完了（DA判定：大幅修正が必要・堅牢性30/100 → 保守ケース・需要実証ゲートを反映） |
| 3 | 代表への確認事項 → 料金帯の再判断 | CEO / COO | **判断事項はすべて回答済み**（第4回 D1〜D13 まで）。残りは代表の確認・記入作業（特商法書面のB案確認・公庫★欄・商標調査・税理士確認） |
| 4 | 経営指針書（理念・ビジョン・方針・5ヵ年計画・単年度計画） | CEO / Strategist | 完成（理念・10年ビジョンは代表確認済み） |
| 5 | 財務書類の確定版（PL・CF・試算表・借入返済表・損益分岐・感度分析） | Finance / Data Analyst | 完成（xlsx＋CSV） |
| 6 | 想定問答集（経営者団体・金融機関向け）・公庫計画書 | Devil's Advocate / Finance | 完成（★印は代表が自分の言葉で補う） |
| 7 | スプレッドシート納品（xlsx/csv） | Finance / QA Reviewer | 納品済み（第4回回答を反映した最終版） |

## ディレクトリ
| パス | 内容 |
|------|------|
| `docs/00_inputs/` | 代表からの原資料（原文ママ）と前提条件 |
| `research/` | 市場調査レポート 01〜05（md）、`data/` に出典付き CSV、`build_research_workbook.py` |
| `analysis/` | フレームワーク17・財務分析10・Devil's Advocate レビュー |
| `finance/` | 財務モデル（xlsx）と生成コード `model/`（`python3 build_model.py` → `python3 sensitivity.py`） |
| `questions/` | 代表への確認事項 |

## 財務モデルの再生成
```bash
cd finance/model && python3 build_model.py && python3 sensitivity.py && python3 report.py && python3 export_csv.py
```
前提値は `finance/model/assumptions.py`（出典つき）。`report.py` は財務分析レポートと plan/ の経営指針書・想定問答集・公庫計画書（md と docx）を、テンプレート（plan/templates/）とモデルの数値から自動生成します。`export_csv.py` は各シートをCSVに出力します。xlsx の『前提条件』シートを直接書き換えても全シートが再計算されますが、感度分析シートは再生成が必要です。
