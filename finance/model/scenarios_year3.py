"""3年目に営業黒字にする条件の試算（2026-12-11・代表の依頼。料金と撮影費の負担は変えない）。

基準のモデルは変えず、ケースごとにコピーを計算し直す。結果は scenarios_year3_results.json。
Usage: python3 scenarios_year3.py
"""
import sys, json, tempfile
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from pathlib import Path
import build_model, sensitivity as S
from inputs import ASSUMP, BYFY
from annual import KPI
from openpyxl import load_workbook

orig_read = S._read
def read(path, reg):
    d = orig_read(path, reg)
    wb = load_workbook(path, data_only=True)
    from inputs import ANNUAL
    an = wb[ANNUAL]
    for k in ("util_peak", "op_profit", "cash_min", "end_total", "revenue"):
        d[k] = [an[f"{c}{reg.row(ANNUAL, k)}"].value or 0 for c in "CDEFG"]
    return d
S._read = read

def scen(key, m):
    return lambda ws, reg: S._set(ws, reg, key, mult=m, col=S._scen_col(ws, reg))
def a(*fns):
    return lambda wb, reg: [f(wb[ASSUMP], reg) for f in fns]
def new(x):  # 新規入会全体 +x（自然流入と広告効率を同じ割合で）
    return [scen("new_mult", 1 + x), scen("cpa", 1 / (1 + x))]
def churn(x):
    return [scen("churn_mult", 1 - x)]
def staff(cols_c, cols_s):
    def fn(wb, reg):
        rc, rs = reg.row(BYFY, "counselors"), reg.row(BYFY, "staff_cost")
        for col, v in cols_c.items(): wb[BYFY][f"{col}{rc}"].value = v
        for col, v in cols_s.items(): wb[BYFY][f"{col}{rs}"].value = v
    return fn
def combo(*fns):
    return lambda wb, reg: [f(wb, reg) for f in fns]

late = staff({"E": 1}, {"E": 0})               # 業務委託を4年目から
half = staff({"E": 1.25}, {"E": 75000})        # 3年目は半分（後半から）
CASES = [
    ("基準", lambda wb, reg: None),
    ("業務委託を4年目から", late),
    ("業務委託を3年目後半から（3年目は半分）", half),
    ("新規入会 +10%", a(*new(0.10))),
    ("新規入会 +15%", a(*new(0.15))),
    ("新規入会 +20%", a(*new(0.20))),
    ("中途退会 −15%", a(*churn(0.15))),
    ("中途退会 −25%", a(*churn(0.25))),
    ("新規+10% ＋ 退会−15%", a(*new(0.10), *churn(0.15))),
    ("業務委託を3年目後半から ＋ 退会−10%", combo(half, a(*churn(0.10)))),
    ("業務委託を3年目後半から ＋ 新規+5%", combo(half, a(*new(0.05)))),
]
model = Path(__file__).resolve().parents[1] / "orbits_financial_model.xlsx"
_, reg = build_model.build(Path(tempfile.mkdtemp()) / "m.xlsx", return_registry=True)
with tempfile.TemporaryDirectory() as tmp:
    rows = S._run_cases(model, reg, CASES, tmp)
json.dump(rows, open(str(Path(__file__).resolve().parent / "scenarios_year3_results.json"), "w"), ensure_ascii=False)
for l, d in rows:
    print(l, [round(v / 1e4) for v in d["op_profit"]], "累計", round(d["op_sum"] / 1e4),
          "稼働", [round(u * 100) for u in d["util_peak"]], "最低現預金", round(min(d["cash_min"][1:]) / 1e4))
