"""Bundle the sourced research CSVs into one spreadsheet (orbits_market_research.xlsx).

Usage: python3 research/build_research_workbook.py
"""
import sys
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
OUT = HERE / "orbits_market_research.xlsx"
FONT = "Arial"
HEAD_FILL = PatternFill("solid", fgColor="1F3864")

SHEETS = [
    ("01_市場マクロ", "01_market_macro.csv", "市場・人口・IBJ統計・TAM/SAM/SOM",
     {"category": "区分", "metric": "指標", "region": "地域", "segment": "セグメント", "value": "値", "unit": "単位",
      "data_year": "データ年", "source_name": "出典", "source_url": "出典URL", "source_type": "ソース種別",
      "confidence": "確信度", "note": "備考"}),
    ("02_競合料金", "02_competitor_pricing.csv", "関西IBJ加盟59社・大手・女性特化/イメコン併設の料金（税込）",
     {"name": "相談所名", "operator": "運営会社", "area": "エリア", "station": "最寄り", "federation": "連盟",
      "women_only": "女性専用", "counselor_gender": "カウンセラー性別", "counselor_count": "カウンセラー数",
      "usp": "特徴・USP", "plan_name": "プラン名", "initial_fee_total": "初期費用合計", "initial_fee_breakdown": "初期費用内訳",
      "monthly_fee": "月会費", "omiai_fee": "お見合い料", "seikon_fee": "成婚料",
      "total_12m_with_seikon": "12ヶ月総額（成婚時）", "tax_included": "税込", "image_consulting": "イメコン",
      "photo_included": "撮影込み", "option_prices": "オプション料金", "source_url": "出典URL",
      "retrieved_date": "取得日", "confidence": "確信度", "note": "備考"}),
    ("03_法務チェック", "03_legal_checklist.csv", "特商法・景表法・個人情報・IBJ規約のチェックリスト",
     {"area": "領域", "item": "項目", "legal_basis": "根拠", "requirement": "要求事項", "impact_on_draft": "原案への影響",
      "countermeasure": "対応策", "priority": "優先度", "deadline_hint": "期限目安", "source_url": "出典URL",
      "confidence": "確信度"}),
    ("04_コスト", "04_cost_benchmarks.csv", "IBJ費用・開業/運営コストのベンチマーク",
     {"item": "項目", "category": "区分", "unit": "単位", "low": "下限", "mid": "中央", "high": "上限", "area": "地域",
      "source_url": "出典URL", "source_type": "ソース種別", "retrieved_date": "取得日", "confidence": "確信度",
      "note": "備考"}),
    ("04_資金調達", "04_funding_options.csv", "融資・補助金の候補と Cometa への適用可否",
     {"program": "制度名", "provider": "実施機関", "type": "種別", "max_amount": "上限額", "interest_rate": "金利",
      "term_years": "期間（年）", "grace_months": "据置（月）", "collateral_guarantor": "担保・保証人",
      "eligibility": "対象要件", "own_funds_requirement": "自己資金要件", "application_timing": "申請時期",
      "applicability_to_cometa": "Cometaへの適用", "source_url": "出典URL", "confidence": "確信度", "note": "備考"}),
    ("05_顧客インサイト", "05_customer_insights.csv", "顧客ニーズ・セグメント・異業種アナロジー",
     {"theme": "テーマ", "segment": "セグメント", "finding": "発見", "metric_value": "数値", "unit": "単位",
      "implication_for_orbits": "Orbitsへの示唆", "source_name": "出典", "source_url": "出典URL",
      "source_type": "ソース種別", "confidence": "確信度"}),
]

INDEX_NOTES = [
    "株式会社Cometa 女性限定 婚活サロン Orbits — 市場調査データ集（2026-11-26 作成）",
    "",
    "■ 使い方: 各シートは1行1ファクト。フィルタで『確信度』『ソース種別』を絞り込めます。",
    "■ 確信度: high/高＝公的統計・上場企業IR・一次資料で確認／medium/中＝公式サイトの検索要約・企業調査／low/低＝二次情報・ブログ・標本小",
    "■ 注意: 調査時に一部サイトへ直接アクセスできず、多くの数値は検索結果の要約から取得しています（確信度に反映）。",
    "   融資・対外資料に使う数値は、出典URLの原典で最終照合してください。IBJ費用（04_コスト）は2026-11-26にIBJ公式で直接確認済み。",
    "■ 詳細な分析・解釈は research/*.md、財務モデルは finance/orbits_financial_model.xlsx を参照。",
    "",
]


def _style_header(cell):
    cell.font = Font(name=FONT, bold=True, color="FFFFFF", size=10)
    cell.fill = HEAD_FILL
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def _write_df(ws, df):
    for j, col in enumerate(df.columns, start=1):
        _style_header(ws.cell(row=1, column=j, value=col))
        width = 14 if "URL" not in col else 40
        if col in ("指標", "相談所名", "項目", "発見", "要求事項", "原案への影響", "対応策", "Orbitsへの示唆", "備考",
                   "特徴・USP", "初期費用内訳", "対象要件", "Cometaへの適用"):
            width = 36
        ws.column_dimensions[ws.cell(row=1, column=j).column_letter].width = width
    for i, rec in enumerate(df.itertuples(index=False), start=2):
        for j, v in enumerate(rec, start=1):
            if pd.isna(v):
                v = None
            cell = ws.cell(row=i, column=j, value=v)
            cell.font = Font(name=FONT, size=9)
            if isinstance(v, (int, float)) and abs(v) >= 1000:
                cell.number_format = "#,##0"
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = ws.dimensions
    ws.row_dimensions[1].height = 30


def build():
    wb = Workbook()
    idx = wb.active
    idx.title = "目次"
    idx.column_dimensions["A"].width = 22
    idx.column_dimensions["B"].width = 60
    idx.column_dimensions["C"].width = 10
    for r, line in enumerate(INDEX_NOTES, start=1):
        idx.cell(row=r, column=1, value=line).font = Font(name=FONT, bold=(r == 1), size=12 if r == 1 else 10)
    top = len(INDEX_NOTES) + 1
    for j, h in enumerate(["シート", "内容", "行数"], start=1):
        _style_header(idx.cell(row=top, column=j, value=h))
    for k, (name, fname, desc, cols) in enumerate(SHEETS, start=1):
        df = pd.read_csv(DATA / fname).rename(columns=cols)
        _write_df(wb.create_sheet(name), df)
        for j, v in enumerate([name, desc, len(df)], start=1):
            idx.cell(row=top + k, column=j, value=v).font = Font(name=FONT, size=10)
    wb.save(OUT)
    return OUT


if __name__ == "__main__":
    print(build())
    sys.exit(0)
