"""Export the figures the representative's website charts need to site/data/model.json.

Reads the recalculated workbook (cached values) and the sensitivity cache, so run it after
`build_model.py` / `sensitivity.py` (export_csv.py calls it at the end).
"""
import json
from datetime import datetime
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parents[2]
WORKBOOK = ROOT / "finance" / "orbits_financial_model.xlsx"
SENS = Path(__file__).with_name("sensitivity_results.json")
OUT = ROOT / "site" / "data" / "model.json"

ANNUAL_ROWS = {
    "new": "新規入会数", "seikon": "成婚退会数", "churn": "中途退会数", "members": "期末在籍会員数",
    "util_peak": "稼働率ピーク", "rev_join": "入会金", "rev_monthly": "月会費", "rev_seikon": "成婚料",
    "revenue": "売上高", "cogs": "売上原価（変動費）", "gross": "売上総利益", "officer": "役員報酬・法定福利費",
    "staff": "スタッフ人件費", "ads": "広告宣伝費", "other_fixed": "その他固定費", "sga": "販管費 合計",
    "op_profit": "営業利益", "interest": "支払利息", "ordinary": "経常利益（税引前）", "net": "当期純利益",
    "op_cf": "営業CF", "fcf": "フリーCF（営業CF＋投資CF。所有物件の家賃・維持費は除く＝Orbits事業の評価用）", "cum_fcf": "累計フリーCF",
    "cash_end": "期末現預金", "cash_min": "期中最低現預金", "loan": "借入金",
    "company_equity": "会社全体の純資産（既存純資産＋累計損益）",
    "new_matsu": "うち松", "new_take": "うち竹", "new_ume": "うち梅", "rev_other": "超過料・その他・返金",
    "onetime": "開業準備費用", "amort": "償却費", "ct": "租税公課（消費税）",
    "invest_cf": "投資CF", "loan_in": "借入実行", "loan_repay": "借入元金返済",
    "capital_in": "既存資金の充当（会社の預金）", "own_in": "自己資金の充当（他社貸付金の回収）",
    "topup_in": "追加調達（資金不足の補填）", "prop_in": "既存資産の充当（所有物件の売却代金）",
    "prop_rent": "営業外収益（所有物件の家賃・売却まで）", "prop_upkeep": "営業外費用（所有物件の維持費・売却まで）",
}
KPI_ROWS = {
    "gross_margin": "売上総利益率（粗利率）", "op_margin": "営業利益率", "bep_sales": "損益分岐点売上高",
    "bep_ratio": "損益分岐点比率", "safety_margin": "安全余裕率", "debt_years": "債務償還年数（借入金÷返済原資）",
    "repay_cover": "返済余力（返済原資−元金返済）", "ltv": "貢献利益LTV（加重平均・1人）",
    "ltv_cac": "LTV ÷ CAC", "arpu": "ARPU（会員1人あたり月間売上）",
    "ar_days": "売上債権回転日数", "repay_source": "返済原資（純利益＋償却費）", "cac": "CAC（広告費＋開業準備販促＋Web/SNS運用 ÷ 新規入会数）",
}
KPI_SCALARS = {
    "npv5": "NPV（5年・残存価値なし）", "irr5": "IRR（5年・残存価値なし）",
    "payback_open": "　同（本格オープン 2027-02 からの年数）",
}
MONTHLY_ROWS = {
    "月次CF": {"cash": "月末残高", "cash_floor": "最低維持現預金ライン（固定支出×基準月数）"},
    "月次PL": {"revenue": "売上高 合計", "op_profit": "営業利益"},
    "会員推移": {"new": "新規入会 合計", "members": "月末在籍 合計", "util": "稼働率（100%超は増員が必要）",
              "cum_seikon": "累計成婚数"},
}


def _rows(ws):
    return {str(ws.cell(r, 1).value).strip(): r for r in range(1, ws.max_row + 1) if ws.cell(r, 1).value}


def _num(v):
    return round(float(v), 4) if isinstance(v, (int, float)) else 0.0


def _series(ws, rows, label, first_col, n):
    r = rows.get(label.strip())
    if r is None:
        raise KeyError(f"{ws.title}: row '{label}' not found")
    return [_num(ws.cell(r, c).value) for c in range(first_col, first_col + n)]


def _prices():
    """Course prices of the representative's draft (case A) and of the adopted case, from assumptions.py."""
    import assumptions as A
    params = {p["key"]: p for p in A.PARAMS if isinstance(p, dict)}
    adopted = params["price_case"]["value"] - 1
    keys = ["join_matsu", "join_take", "join_ume", "monthly_matsu", "monthly_take", "monthly_ume",
            "seikon_matsu", "seikon_take", "seikon_ume", "omiai_excess_fee", "refund_rate"]
    fund = {k: params[k]["value"] for k in ("own_funds", "loan1_amount", "loan2_amount", "loan1_rate", "loan1_term", "loan1_grace",
                                            "prop_sale_amount", "prop_rent_monthly", "prop_upkeep_annual")}
    fund["prop_sale_date"] = params["prop_sale_date"]["value"].strftime("%Y-%m")
    service = {"matsu_cap": params["matsu_cap"]["value"], "photo_matsu": params["photo_matsu"]["value"],
               "mix": {c: params[f"mix_{c}"]["values"][adopted] for c in ("matsu", "take", "ume")},
               "hours": {c: params[f"hours_{c}"]["value"] for c in ("matsu", "take", "ume")}}
    by_fy = {p["key"]: p for p in A.BY_FY if isinstance(p, dict)}
    fund["capital_in"] = by_fy["capital_in"]["values"][0]
    return {
        "funding": fund, "service": service,
        "draft": {k: params[k]["values"][0] for k in keys},
        "adopted": {k: params[k]["values"][adopted] for k in keys},
        "adopted_case": "ABC"[adopted],
    }


def export():
    wb = openpyxl.load_workbook(WORKBOOK, data_only=True)
    an, kp = wb["年次計画"], wb["経営指標"]
    an_rows, kp_rows = _rows(an), _rows(kp)
    annual = {k: _series(an, an_rows, lab, 3, 6) for k, lab in ANNUAL_ROWS.items()}
    kpi = {k: _series(kp, kp_rows, lab, 3, 6) for k, lab in KPI_ROWS.items()}
    kpi.update({k: _num(kp.cell(kp_rows[lab.strip()], 3).value) for k, lab in KPI_SCALARS.items()})

    monthly = {}
    months = None
    for sheet, mapping in MONTHLY_ROWS.items():
        ws = wb[sheet]
        rows = _rows(ws)
        n = ws.max_column - 2
        if months is None:
            months = [ws.cell(3, c).value.strftime("%Y-%m") for c in range(3, 3 + n)]
        for key, lab in mapping.items():
            monthly[key] = _series(ws, rows, lab, 3, n)

    sens = json.loads(SENS.read_text()) if SENS.exists() else {}
    prices = _prices()
    pick = ("op_sum", "cash_min", "topup", "op2", "util2", "util5")
    cases = [{"label": k, **{f: _num(v.get(f, 0)) for f in pick}} for k, v in sens.get("results", [])]
    financing = [{"label": k, **{f: _num(v.get(f, 0)) for f in pick}} for k, v in sens.get("financing", [])]

    data = {
        "generated": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "years": ["1年目（第6期）", "2年目（第7期）", "3年目（第8期）", "4年目（第9期）", "5年目（第10期）", "6年目（第11期）"],
        "year_ranges": ["2026/11〜2027/10", "2027/11〜2028/10", "2028/11〜2029/10", "2029/11〜2030/10",
                        "2030/11〜2031/10", "2031/11〜2032/10"],
        "annual": annual, "kpi": kpi, "months": months, "monthly": monthly,
        "sensitivity": cases, "financing": financing, "prices": prices,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
    return OUT


if __name__ == "__main__":
    print(export())
