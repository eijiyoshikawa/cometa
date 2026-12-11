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
from annual import KPI
from inputs import ANNUAL, ASSUMP, BYFY
from unit import BEP
from xlsx_helpers import FMT, SECTION_FILL, font, style_header_cell

RECALC = Path("/root/.claude/skills/synced/b71b4c1c-23bb-4a0c-a74e-474dd5cb8c08_"
              "e8e341eb-371f-408c-ab5d-11452ab7bb38/xlsx/scripts/recalc.py")
SHEET = "感度分析"
CACHE = Path(__file__).resolve().parent / "sensitivity_results.json"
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


def _a(fn):
    """Adapt a (assumption_ws, reg) setter to the (workbook, reg) signature."""
    return lambda wb, reg: fn(wb[ASSUMP], reg)


def cases():
    def price(m):
        return _a(lambda ws, reg: [_set(ws, reg, k, mult=m, col=_price_col(ws, reg)) for k in PRICE_KEYS])

    def scen(key, m):
        return lambda ws, reg: _set(ws, reg, key, mult=m, col=_scen_col(ws, reg))

    def mix(d):
        def fn(ws, reg):
            col = _price_col(ws, reg)
            _set(ws, reg, "mix_matsu", value=ws[f"{col}{reg.row(ASSUMP, 'mix_matsu')}"].value + d, col=col)
            _set(ws, reg, "mix_ume", value=ws[f"{col}{reg.row(ASSUMP, 'mix_ume')}"].value - d, col=col)
        return _a(fn)

    def combo(*fns):
        return _a(lambda ws, reg: [f(ws, reg) for f in fns])

    def contractor_early(wb, reg):
        rc, rs = reg.row(BYFY, "counselors"), reg.row(BYFY, "staff_cost")
        wb[BYFY][f"D{rc}"].value = 1.5
        wb[BYFY][f"D{rs}"].value = 150000

    def simplified_off(wb, reg):
        r = reg.row(BYFY, "ct_simplified")
        for col in "CDEFGH":
            wb[BYFY][f"{col}{r}"].value = 0

    def taxable(wb, reg):
        r = reg.row(BYFY, "ct_taxable")
        for col in "CDEFGH":
            wb[BYFY][f"{col}{r}"].value = 0

    return [
        ("基準（採用シナリオ・採用価格）", lambda wb, reg: None),
        ("シナリオ：悲観（アップサイド/ダウンサイドの総合）", _a(lambda ws, reg: _set(ws, reg, "scenario", value=1))),
        ("シナリオ：楽観", _a(lambda ws, reg: _set(ws, reg, "scenario", value=3))),
        ("価格ケースA（代表原案）", _a(lambda ws, reg: _set(ws, reg, "price_case", value=1))),
        ("価格ケースC（関西中央値準拠）", _a(lambda ws, reg: _set(ws, reg, "price_case", value=3))),
        ("返金率10%（初期パッケージが提供済み役務と認められた場合の上振れ）",
         _a(lambda ws, reg: _set(ws, reg, "refund_rate", value=0.10, col=_price_col(ws, reg)))),
        ("価格 −20%（初期費用・月会費・成婚料）", price(0.8)),
        ("価格 +20%", price(1.2)),
        ("自然流入 −30%（新規全体で約−22%）", _a(scen("new_mult", 0.7))),
        ("新規入会全体 −30%（自然流入−30%・広告効率−30%）", combo(scen("new_mult", 0.7), scen("cpa", 1 / 0.7))),
        ("新規入会全体 +30%", combo(scen("new_mult", 1.3), scen("cpa", 1 / 1.3))),
        ("成婚率 −20%", _a(scen("seikon_mult", 0.8))),
        ("成婚率 +20%", _a(scen("seikon_mult", 1.2))),
        ("中途退会率 +30%", _a(scen("churn_mult", 1.3))),
        ("中途退会率 −30%", _a(scen("churn_mult", 0.7))),
        ("梅の追加申込なし（月10件を超える申込 0件）", _a(lambda ws, reg: _set(ws, reg, "omiai_excess_cnt", value=0))),
        ("梅の追加申込 1人月1件（5,500円）", _a(lambda ws, reg: _set(ws, reg, "omiai_excess_cnt", value=1.0))),
        ("広告CPA +50%", _a(scen("cpa", 1.5))),
        ("広告CPA −30%", _a(scen("cpa", 0.7))),
        ("構成比 松+10pt（梅−10pt）", mix(0.10)),
        ("構成比 松−10pt（梅+10pt）", mix(-0.10)),
        ("複合ダウンサイド（新規−30%・成婚−20%・CPA+50%）",
         combo(scen("new_mult", 0.7), scen("seikon_mult", 0.8), scen("cpa", 1.5))),
        ("コスト・金利ストレス（変動費＋売上の5%・金利＋2%）",
         _a(lambda ws, reg: (_set(ws, reg, "cost_stress", value=0.05), _set(ws, reg, "rate_stress", value=0.02)))),
        ("入金遅延（売上の全額が翌月入金）", _a(lambda ws, reg: _set(ws, reg, "collection_lag", value=1.0))),
        ("参考：消費税の納付なし（免税だった場合）", taxable),
        ("参考：本則課税のまま（2年目以降も簡易課税を選ばない）", simplified_off),
        ("参考：借入なし（＝必要資金の総額を把握）", _a(lambda ws, reg: _set(ws, reg, "loan1_amount", value=0))),
        ("参考：移動を半減しない（対面エリアを巡回・移動0.5h）", _a(lambda ws, reg: _set(ws, reg, "travel_ratio", value=0.5))),
        ("運用：業務委託カウンセラーを2年目から前倒し", contractor_early),
        ("参考：目標を置く前の控えめな見込み（新規入会の目標 +15% なし）",
         _a(lambda ws, reg: _set(ws, reg, "new_target", value=1.0))),
        ("運用：松の対面を月1回→オンライン併用（対面0.5h）",
         _a(lambda ws, reg: _set(ws, reg, "f2f_hours_matsu", value=0.5))),
    ]


def matrix_cases():
    out = []
    for pc, pname in ((1, "A 代表原案"), (2, "B 推奨たたき台"), (3, "C 関西中央値")):
        for sc, sname in ((1, "悲観"), (2, "標準"), (3, "楽観")):
            fn = _a(lambda ws, reg, pc=pc, sc=sc: (_set(ws, reg, "price_case", value=pc),
                                                    _set(ws, reg, "scenario", value=sc)))
            out.append((f"{pname} × {sname}", fn))
    return out


def financing_cases():
    out = []
    structures = [
        ("300万・10年・据置24ヶ月", {"loan1_amount": 3000000, "loan1_term": 120, "loan1_grace": 24}, 0),
        ("500万・10年・据置24ヶ月", {"loan1_amount": 5000000, "loan1_term": 120, "loan1_grace": 24}, 0),
        ("700万・10年・据置24ヶ月（基準・代表回答）", {"loan1_amount": 7000000, "loan1_term": 120, "loan1_grace": 24}, 0),
        ("1,000万・10年・据置24ヶ月", {"loan1_amount": 10000000, "loan1_term": 120, "loan1_grace": 24}, 0),
    ]
    for pc, pname in ((2, "B"),):
        for sname, params, own in structures:
            def fn(wb, reg, pc=pc, params=params, own=own):
                ws = wb[ASSUMP]
                _set(ws, reg, "price_case", value=pc)
                for k, v in params.items():
                    _set(ws, reg, k, value=v)
                if own:
                    r = reg.row(BYFY, "capital_in")
                    wb[BYFY][f"C{r}"].value += own
            out.append((f"価格{pname} × {sname}", fn))
    return out


def conservative_cases():
    """Devil's Advocate recommended adjustments (analysis/devils_advocate_review.md)."""
    def setp(**kv):
        def fn(wb, reg):
            ws = wb[ASSUMP]
            for k, v in kv.items():
                if k == "refund_b":
                    _set(ws, reg, "refund_rate", value=v, col="D")
                elif k == "organic":
                    r = reg.row(BYFY, "organic_new")
                    for c in "CDEFGH":
                        wb[BYFY][f"{c}{r}"].value = wb[BYFY][f"{c}{r}"].value * v
                elif k == "matsu_flat":
                    _set(ws, reg, "seikon_h_matsu", value=0.033)
                    _set(ws, reg, "churn_h_matsu", value=0.067)
                else:
                    _set(ws, reg, k, value=v)
        return fn
    loan = dict(loan1_amount=12000000, loan1_term=120, loan1_grace=24)
    return [
        ("B × 松の成婚上振れなし（竹と同率）", setp(price_case=2, matsu_flat=True)),
        ("B × 自然流入−30%", setp(price_case=2, organic=0.7)),
        ("B × 自然流入−50%", setp(price_case=2, organic=0.5)),
        ("保守ケース：B × 松上振れなし × 自然流入−30%", setp(price_case=2, matsu_flat=True, organic=0.7)),
        ("保守ケース ＋ 借入1,200万・10年・据置24ヶ月", setp(price_case=2, matsu_flat=True, organic=0.7, **loan)),
    ]


def run_conservative(model_path):
    _, reg = build_model.build(model_path, return_registry=True)
    cache = json.loads(CACHE.read_text())
    with tempfile.TemporaryDirectory() as tmp:
        cons = _run_cases(model_path, reg, conservative_cases(), tmp)
    cache["conservative"] = cons
    CACHE.write_text(json.dumps(cache, ensure_ascii=False))
    _write_sheet(model_path, cache["results"], cache["matrix"], cache.get("financing"), cons)
    _recalc(model_path)


def _run_cases(model_path, reg, case_list, tmp):
    rows = []
    for label, fn in case_list:
        path = Path(tmp) / "case.xlsx"
        shutil.copy(model_path, path)
        wb = load_workbook(path)
        fn(wb, reg)
        wb.save(path)
        _recalc(path)
        rows.append((label, _read(path, reg)))
        print(f"done: {label}", flush=True)
    return rows


def run_financing(model_path):
    """Run only the financing table and rewrite the sheet using cached results for the rest."""
    _, reg = build_model.build(model_path, return_registry=True)
    cache = json.loads(CACHE.read_text())
    with tempfile.TemporaryDirectory() as tmp:
        fin = _run_cases(model_path, reg, financing_cases(), tmp)
    cache["financing"] = fin
    CACHE.write_text(json.dumps(cache, ensure_ascii=False))
    _write_sheet(model_path, cache["results"], cache["matrix"], fin, cache.get("conservative"))
    _recalc(model_path)


def _recalc(path):
    out = subprocess.run([sys.executable, str(RECALC), str(path), "120"], capture_output=True, text=True)
    res = json.loads(out.stdout)
    if res.get("status") != "success":
        raise RuntimeError(f"recalc failed: {res}")


def _read(path, reg):
    wb = load_workbook(path, data_only=True)
    an, bep, kpi = wb[ANNUAL], wb[BEP], wb[KPI]

    def row(sheet, key):
        return [sheet[f"{c}{reg.row(sheet.title, key)}"].value or 0 for c in FY_COLS]

    rev, op, cmin, cash = (row(an, k) for k in ("revenue", "op_profit", "cash_min", "cash_end"))
    # 年度インデックス: 0=1年目(2026/11-2027/10) … 4=5年目 / 5=6年目(参考)
    return {
        "rev1": rev[0], "rev3": rev[2], "rev5": rev[4], "op1": op[0], "op2": op[1], "op3": op[2], "op5": op[4],
        "op_sum": sum(op[0:5]), "cash_min": min(cmin[1:]), "cash5": cash[4],
        "topup": row(an, "bs_topup")[4], "need_new2": row(bep, "need_new")[1], "end5": row(an, "end_total")[4],
        "npv": row(kpi, "npv_tv")[0], "payback": row(kpi, "payback")[0],
        "util2": row(an, "util_peak")[1], "util5": row(an, "util_peak")[4],
    }


COLUMNS = [("rev1", "売上 1年目", "yen"), ("rev3", "売上 3年目", "yen"), ("rev5", "売上 5年目", "yen"),
           ("op1", "営業利益 1年目", "yen"), ("op2", "営業利益 2年目（役員報酬開始）", "yen"),
           ("op3", "営業利益 3年目", "yen"), ("op5", "営業利益 5年目", "yen"),
           ("op_sum", "営業利益 5年累計", "yen"), ("topup", "追加調達必要額（計画借入に上乗せ）", "yen"),
           ("cash_min", "2〜6年目の最低現預金", "yen"), ("cash5", "5年目末 現預金", "yen"),
           ("end5", "5年目末 在籍会員", "num1"), ("need_new2", "損益分岐 必要新規/月（2年目）", "num1"),
           ("npv", "NPV（残存価値込）", "yen"), ("payback", "投資回収年（0=期間内未回収）", "num2"),
           ("util2", "代表の稼働率 2年目", "pct"), ("util5", "代表の稼働率 5年目", "pct")]


def run(model_path):
    _, reg = build_model.build(model_path, return_registry=True)
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        for label, fn in cases():
            path = Path(tmp) / "case.xlsx"
            shutil.copy(model_path, path)
            wb = load_workbook(path)
            fn(wb, reg)
            wb.save(path)
            _recalc(path)
            results.append((label, _read(path, reg)))
            print(f"done: {label}", flush=True)
        matrix = []
        for label, fn in matrix_cases():
            path = Path(tmp) / "case.xlsx"
            shutil.copy(model_path, path)
            wb = load_workbook(path)
            fn(wb, reg)
            wb.save(path)
            _recalc(path)
            matrix.append((label, _read(path, reg)))
            print(f"done: {label}", flush=True)
    CACHE.write_text(json.dumps({"results": results, "matrix": matrix}, ensure_ascii=False))
    _write_sheet(model_path, results, matrix)
    _recalc(model_path)
    return results


def _write_sheet(model_path, results, matrix, financing=None, conservative=None):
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
            c.font = font(bold=(i == 0), color="C00000" if key == "topup" and vals[key] > 0 else "000000")
        if i == 0:
            for j in range(1, len(COLUMNS) + 2):
                ws.cell(row=r, column=j).fill = SECTION_FILL
    r = 6 + len(results)
    _table(ws, r, "価格ケース × シナリオ マトリクス（料金判断用）", matrix)
    r = r + len(matrix) + 4
    if financing:
        _table(ws, r, "資金調達案の比較（標準シナリオ。追加調達必要額＝計画借入に上乗せが必要な額）", financing)
        r = r + len(financing) + 4
    if conservative:
        _table(ws, r, "Devil's Advocate 指摘を反映した保守ケース（標準シナリオ。analysis/devils_advocate_review.md）", conservative)
        r = r + len(conservative) + 4
    ws.cell(row=r, column=1, value="基準との差（5年累計営業利益）").font = font(bold=True)
    for i, (label, vals) in enumerate(results[1:], start=1):
        ws.cell(row=r + i, column=1, value=label).font = font(size=9)
        c = ws.cell(row=r + i, column=2, value=vals["op_sum"] - base["op_sum"])
        c.number_format = FMT["yen"]
        c.font = font(size=9)
    wb.save(model_path)


def _table(ws, top, title, rows):
    ws.cell(row=top, column=1, value=title).font = font(bold=True)
    style_header_cell(ws.cell(row=top + 1, column=1, value="ケース"))
    for j, (_, lab, _) in enumerate(COLUMNS, start=2):
        style_header_cell(ws.cell(row=top + 1, column=j, value=lab))
    ws.row_dimensions[top + 1].height = 32
    for i, (label, vals) in enumerate(rows):
        r = top + 2 + i
        ws.cell(row=r, column=1, value=label).font = font()
        for j, (key, _, fmt) in enumerate(COLUMNS, start=2):
            c = ws.cell(row=r, column=j, value=vals[key])
            c.number_format = FMT[fmt]
            c.font = font(color="C00000" if key == "topup" and vals[key] > 0 else "000000")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    target = Path(args[0]) if args else build_model.DEFAULT_OUT
    if "--financing-only" in sys.argv:
        run_financing(target)
    elif "--conservative-only" in sys.argv:
        run_conservative(target)
    elif "--write-only" in sys.argv:
        build_model.build(target)
        c = json.loads(CACHE.read_text())
        _write_sheet(target, c["results"], c["matrix"], c.get("financing"), c.get("conservative"))
        _recalc(target)
    else:
        run(target)
        run_financing(target)
        run_conservative(target)
