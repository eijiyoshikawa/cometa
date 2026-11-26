# 株式会社Cometa — 事業計画リポジトリ

新規事業「女性限定 婚活サロン Orbits」（結婚相談所・IBJ加盟・2027-12-16 開業）の
市場調査 → 分析 → 経営指針書 → 5ヵ年計画 → 財務書類（PL/CF/試算表/借入返済表）を管理する。

## 絶対前提（変更禁止。詳細は docs/00_inputs/premises.md）
- 会計期間: 毎年 11/1〜翌10/31
- 開業: 2027-12-16 / IBJ 加盟 / 対象: 25歳以上の女性
- 役員報酬: 月30万円（法定福利費込み 月35万円で計上）— 変更しない
- 初期手元資金: 0円（借入等で調達）
- 料金帯: 代表原案は候補。市場調査・SWOT 完了後に再判断（勝手に確定しない）

## 成果物の着地先（重要）
- 最終形はスプレッドシートだが、**この環境に連携している Google アカウントとは別のアカウント**に置く。
- よって **連携中の Google Drive / Sheets / Docs / Notion には書き込まない**。
- 納品は本リポジトリ内の `.xlsx`（Google スプレッドシートで開ける関数のみ使用）と `.csv`（UTF-8）。

## ディレクトリ
| パス | 内容 |
|------|------|
| `docs/00_inputs/` | 代表からの原資料（原文ママ・編集禁止）と前提条件 |
| `research/` | 市場調査レポート（md）。`research/data/` に出典付きの数値 CSV |
| `analysis/` | SWOT / 3C / PEST / 5Forces / STP / VRIO / ユニットエコノミクス / 原案レビュー |
| `plan/` | 経営指針書・5ヵ年計画・アクションプラン |
| `finance/` | 財務モデル（xlsx）・CF表・試算表・借入返済表・損益分岐 |
| `questions/` | 代表への確認事項（回答待ち／回答済みを管理） |

## ルール
- 数値には出典（URL・データ年・確信度）を必ず付ける。推計値は「推計」と明記し、計算式を残す。
- 仮置きの数値は `【仮】` と明示し、どの質問への回答で確定するかを紐づける。
- 判断が必要な事項は `questions/` にまとめ、代表にまとめて質問する。
- 使用エージェント（agents リポジトリ）: Market Researcher / Marketing Analyst / Analogy Finder / Legal / Finance / Subsidy Scout / Strategist / Devil's Advocate / Data Analyst / QA Reviewer / CEO
- コミットは実変更があるときのみ（空コミット禁止）。Conventional Commits 形式。
