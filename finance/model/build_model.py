"""Build the Orbits financial model workbook (formula-driven, Google Sheets compatible).

Usage: python3 build_model.py [output.xlsx]
"""
import sys
from pathlib import Path

from openpyxl import Workbook

import inputs
from annual import build_annual, build_kpi, build_loan
from budget import build_budget
from inputs import ASSUMP, BYFY, ONETIME, Ctx
from monthly import build_cf, build_members, build_pl, build_tb
from unit import build_bep, build_unit
from xlsx_helpers import Registry, font

DEFAULT_OUT = Path(__file__).resolve().parents[1] / "orbits_financial_model.xlsx"

README_LINES = [
    ("株式会社Cometa 女性限定 婚活サロン Orbits — 事業計画・財務モデル", True),
    ("", False),
    ("■ 使い方", True),
    ("1. 『前提条件』F列の採用シナリオ（1悲観/2標準/3楽観）と採用価格ケース（1代表原案/2推奨案/3自由入力）を切り替えると全シートが再計算されます。", False),
    ("2. 青字＝入力値、黒字＝計算式、緑字＝他シート参照、黄色セル＝重要前提。入力は青字セルのみ変更してください。", False),
    ("3. 赤字の出典『【仮】』は調査結果または代表の回答で確定する予定の仮置き値です。", False),
    ("4. 会計期間は11月1日〜翌10月31日。1年目=2026/11-2027/10（2026/12/16 リリース＝HP・SNS公開と事前相談、2027/2/1ごろ本格オープン＝入会受付・広告・対面開始）。", False),
    ("5. 役員報酬は月30万円＋法定福利費5万円＝月35万円で固定（代表指示）。支給は2027/11（2年目）から。期首手元資金は0円。会社の預金45万円、自己資金200万円（他社貸付金の回収・2027/1）、公庫借入700万円（2027/4）、所有物件の売却代金 約500万円（2027/10まで。売却までは家賃−維持費＝月10万円）で調達。", False),
    ("", False),
    ("■ シート構成", True),
    ("前提条件 / 年度別前提 / 初期投資・一時項目 … 入力シート", False),
    ("会員推移 … 新規入会・成婚退会・中途退会・在籍数・カウンセラー稼働率（月次）", False),
    ("月次PL / 月次CF / 月次試算表 … 損益計画・CF計算書（間接法）＋資金繰り表（直接法）・バーンレート/ランウェイ・貸借対照表＋累計損益", False),
    ("年次計画 … 5ヵ年計画（PL・法人税・CF・BS）", False),
    ("経営指標 … 収益性（EBITDA・ROE・ROA）・損益分岐点・安全性（流動比率・D/E・債務償還年数）・回転期間/CCC・LTV/CAC・NPV/IRR/回収期間", False),
    ("予実管理 … 実績（試算表）を入力すると予算との差異・達成率・数量/単価要因を自動計算", False),
    ("損益分岐 … 必要な新規入会数・在籍会員数（損益ベース／資金ベース）", False),
    ("ユニットエコノミクス … コース別に会員1人の期待売上・変動費・貢献利益・対応時間", False),
    ("借入返済表 … 借入①②の返済予定表（元金均等・据置対応）", False),
    ("感度分析 … 主要変数を動かした結果（生成時点の静的値。前提変更後はスクリプト再実行）", False),
    ("", False),
    ("■ モデルの主な近似", True),
    ("・会員の退会は月次ハザード率で表現。入会から3ヶ月目までは成婚退会しない近似（IBJの平均在籍期間を踏まえた簡略化）。", False),
    ("・消費税は税込経理。1年目は本則課税（売上の消費税−課税仕入の消費税）、2年目からは簡易課税（売上の消費税×（1−みなし仕入率50%））を租税公課に計上し、期末2ヶ月後に納付。物件の家賃・売却にかかる消費税はモデルに含めていない（税理士確認）。", False),
    ("・法人税等は年度の課税所得×実効税率＋均等割。欠損金は全額繰越控除（中小法人）。期末月に計上し2ヶ月後に納付。", False),
    ("・Google スプレッドシートへは『ファイル→インポート→アップロード』で取り込めます（Excel 2007 互換の関数のみ使用。MAXIFS/MINIFS は両対応）。", False),
]


def build_readme(wb):
    ws = wb.active
    ws.title = "はじめに"
    ws.column_dimensions["A"].width = 150
    for r, (text, bold) in enumerate(README_LINES, start=1):
        ws.cell(row=r, column=1, value=text).font = font(bold=bold, size=12 if r == 1 else 10)


def build(out_path=DEFAULT_OUT, return_registry=False):
    wb = Workbook()
    reg = Registry()
    ctx = Ctx(wb, reg)
    build_readme(wb)
    inputs.build_assumptions(wb.create_sheet(ASSUMP), reg)
    by_fy_ws = wb.create_sheet(BYFY)
    inputs.register_by_fy(reg)
    inputs.build_one_time(wb.create_sheet(ONETIME))
    sheets = [build_members(wb, reg, ctx), build_pl(wb, reg, ctx), build_cf(wb, reg, ctx),
              build_tb(wb, reg, ctx), build_annual(wb, reg, ctx), build_kpi(wb, reg, ctx),
              build_bep(wb, reg, ctx)]
    build_unit(wb, reg, ctx)
    build_loan(wb, reg, ctx)
    build_budget(wb, reg)
    inputs.build_by_fy(by_fy_ws, reg)
    for s in sheets:
        s.render()
    wb.save(out_path)
    return (out_path, reg) if return_registry else out_path


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_OUT
    print(build(out))
