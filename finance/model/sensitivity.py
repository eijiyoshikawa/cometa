"""Sensitivity & scenario analysis by recalculating the real workbook per case.

Writes a static '感度分析' sheet into the model (values as of generation time).
Usage: python3 sensitivity.py [model.xlsx]
"""
import json
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

from openpyxl import load_workbook

import build_model
from inputs import ANNUAL, ASSUMP
from unit import BEP
from xlsx_helpers import FMT, SECTION_FILL, font, style_header_cell

RECALC = Path("/root/.claude/skills/synced/b71b4c1c-23bb-4a0c-a74e-474dd5cb8c08_"
              "e8e341eb-371f-408c-ab5d-11452ab7bb38/xlsx/scripts/recalc.py")
SHEET = "感度分析"
PRICE_KEYS = [f"{k}_{c}" for k in ("join", "monthly", "seikon") for c in ("matsu", "take", "ume")]
FY_COLS = "CDEFGH"


def _set(ws, reg, key, value=None, mult=None, col=None):
    r = reg.row(ASSUMP, key)
    col = col or "F"
    cell = ws[f"{col}{r}"]
    cell.value = value if value is not None else cell.value * mult


def _price_col(ws, reg):
    return "CDE"[int(ws[f"F{reg.row(ASSUMP, 'price_case')}"].value) - 1]


def _scen_col(ws, reg):
    return "CDE"[int(ws[f"F{reg.row(ASSUMP, 'scenario')}"].value) - 1]


def cases():
    def price(m):
        return lambda ws, reg: [_set(ws, reg, k, mult=m, col=_price_col(ws, reg)) for k in PRICE_KEYS]

    def scen(key, m):
        return lambda ws, reg: _set(ws, reg, key, mult=m, col=_scen_col(ws, reg))

    def plain(key, m):
        return lambda ws, reg: [_set(ws, reg, f"{key}_{c}", mult=m) for c in ("matsu", "take", "ume")]

    def mix(d):
        def fn(ws, reg):
            _set(ws, reg, "mix_matsu", value=ws[f"F{reg.row(ASSUMP, 'mix_matsu')}"].value + d)
            _set(ws, reg, "mix_ume", value=ws[f"F{reg.row(ASSUMP, 'mix_ume')}"].value - d)
        return fn

    return [
        ("基準（採用シナリオ・採用価格）", lambda ws, reg: None),
        ("シナリオ：悲観", lambda ws, reg: _set(ws, reg, "scenario", value=1)),
        ("シナリオ：楽観", lambda ws, reg: _set(ws, reg, "scenario", value=3)),
        ("価格 −20%（入会金・月会費・成婚料）", price(0.8)),
        ("価格 +20%", price(1.2)),
        ("新規入会数 −30%", scen("new_mult", 0.7)),
        ("新規入会数 +30%", scen("new_mult", 1.3)),
        ("成婚率 −20%", scen("seikon_mult", 0.8)),
        ("成婚率 +20%", scen("seikon_mult", 1.2)),
        ("中途退会率 +30%", scen("churn_mult", 1.3)),
        ("中途退会率 −30%", scen("churn_mult", 0.7)),
        ("広告CPA +50%", scen("cpa", 1.5)),
        ("広告CPA −30%", scen("cpa", 0.7)),
        ("構成比 松+10pt（梅−10pt）", mix(0.10)),
        ("構成比 松−10pt（梅+10pt）", mix(-0.10)),
        ("参考：借入なし（必要資金の把握）", lambda ws, reg: _set(ws, reg, "loan1_amount", value=0)),
    ]


def _recalc(path):
    out = subprocess.run([sys.executable, str(RECALC), str(path), "120"], capture_output=True, text=True)
    res = json.loads(out.stdout)
    if res.get("status") != "success":
        raise RuntimeError(f"recalc failed: {res}")


def _read(path, reg):
    wb = load_workbook(path, data_only=True)
    an, bep = wb[ANNUAL], wb[BEP]

    def row(sheet, key):
        return [sheet[f"{c}{reg.row(sheet.title, key)}"].value or 0 for c in FY_COLS]

    rev, op, cmin, cash = (row(an, k) for k in ("revenue", "op_profit", "cash_min", "cash_end"))
    return {
        "rev1": rev[1], "rev3": rev[3], "rev5": rev[5], "op1": op[1], "op3": op[3], "op5": op[5],
        "op_sum": sum(op[1:]), "cash_min": min(cmin), "cash5": cash[5],
        "need_new2": row(bep, "need_new")[2], "end5": row(an, "end_total")[5],
    }


COLUMNS = [("rev1", "売上 1年目", "yen"), ("rev3", "売上 3年目", "yen"), ("rev5", "売上 5年目", "yen"),
           ("op1", "営業利益 1年目", "yen"), ("op3", "営業利益 3年目", "yen"), ("op5", "営業利益 5年目", "yen"),
           ("op_sum", "営業利益 5年累計", "yen"), ("cash_min", "期間中 最低現預金", "yen"),
           ("cash5", "5年目末 現預金", "yen"), ("end5", "5年目末 在籍会員", "num1"),
           ("need_new2", "損益分岐 必要新規/月（2年目）", "num1")]


def run(model_path):
    _, reg = build_model.build(model_path, return_registry=True)
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        for label, fn in cases():
            path = Path(tmp) / "case.xlsx"
            shutil.copy(model_path, path)
            wb = load_workbook(path)
            fn(wb[ASSUMP], reg)
            wb.save(path)
            _recalc(path)
            results.append((label, _read(path, reg)))
            print(f"done: {label}", flush=True)
    _write_sheet(model_path, results)
    _recalc(model_path)
    return results


def _write_sheet(model_path, results):
    wb = load_workbook(model_path)
    if SHEET in wb.sheetnames:
        del wb[SHEET]
    ws = wb.create_sheet(SHEET)
    ws["A1"] = "感度分析・シナリオ比較（生成時点の静的値。前提変更後は finance/model/sensitivity.py を再実行）"
    ws["A1"].font = font(bold=True, size=12)
    ws["A2"] = f"生成: {datetime.now():%Y-%m-%d %H:%M} ／ 各ケースは基準から1項目だけを変更して全シートを再計算した結果"
    ws["A2"].font = font(size=9, italic=True)
    ws.column_dimensions["A"].width = 38
    style_header_cell(ws.cell(row=4, column=1, value="ケース"))
    for j, (_, lab, _) in enumerate(COLUMNS, start=2):
        style_header_cell(ws.cell(row=4, column=j, value=lab))
        ws.column_dimensions[ws.cell(row=4, column=j).column_letter].width = 15
    ws.row_dimensions[4].height = 32
    base = results[0][1]
    for i, (label, vals) in enumerate(results):
        r = 5 + i
        ws.cell(row=r, column=1, value=label).font = font(bold=(i == 0))
        for j, (key, _, fmt) in enumerate(COLUMNS, start=2):
            c = ws.cell(row=r, column=j, value=vals[key])
            c.number_format = FMT[fmt]
            c.font = font(bold=(i == 0), color="C00000" if key == "cash_min" and vals[key] < 0 else "000000")
        if i == 0:
            for j in range(1, len(COLUMNS) + 2):
                ws.cell(row=r, column=j).fill = SECTION_FILL
    r = 6 + len(results)
    ws.cell(row=r, column=1, value="基準との差（5年累計営業利益）").font = font(bold=True)
    for i, (label, vals) in enumerate(results[1:], start=1):
        ws.cell(row=r + i, column=1, value=label).font = font(size=9)
        c = ws.cell(row=r + i, column=2, value=vals["op_sum"] - base["op_sum"])
        c.number_format = FMT["yen"]
        c.font = font(size=9)
    wb.save(model_path)


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else build_model.DEFAULT_OUT
    run(target)
