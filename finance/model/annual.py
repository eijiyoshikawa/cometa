"""Annual sheets: 年次計画 / 経営指標 / 借入返済表."""
from openpyxl.utils import get_column_letter as col_letter

from inputs import ANNUAL
from monthly import CF, COURSES, FIRST_COL, FIXED_ITEMS, LOAN, MEMBERS, PL, R_FY, TB
from xlsx_helpers import (FMT, FY_LABELS, GREEN, N_FY, N_MONTHS, TOTAL_FILL, TimeSheet, font,
                          style_header_cell)

KPI = "経営指標"
UNIT = "ユニットエコノミクス"
R_IDX = 3
M_FIRST, M_LAST = col_letter(FIRST_COL), col_letter(FIRST_COL + N_MONTHS - 1)


class AnnualSheet(TimeSheet):
    def __init__(self, wb, reg, title, subtitle, total_col=True):
        super().__init__(wb, reg, title, N_FY, 3, 4, label_width=40)
        self.subtitle = subtitle
        self.total_col = total_col
        self.sum_rows = []

    def idx(self, i):
        return f"{self.col(i)}${R_IDX}"

    def msum(self, sheet, keys):
        def fn(i):
            parts = [f"SUMIF('{sheet}'!${M_FIRST}${R_FY}:${M_LAST}${R_FY},{self.idx(i)},"
                     f"'{sheet}'!${M_FIRST}${self.reg.row(sheet, k)}:${M_LAST}${self.reg.row(sheet, k)})"
                     for k in keys]
            return "=" + "+".join(parts)
        return fn

    def mend(self, sheet, key):
        r = self.reg.row(sheet, key)
        return lambda i: f"=INDEX('{sheet}'!${M_FIRST}${r}:${M_LAST}${r},12*({self.idx(i)}+1))"

    def flow(self, key, label, sheet, keys, fmt="yen", total=False, sign=""):
        fn = self.msum(sheet, keys)
        r = self.line(key, label, "円" if fmt == "yen" else "人", (lambda i: "=" + sign + fn(i)[1:]) if sign
                      else fn, fmt=fmt, total=total)
        self.sum_rows.append(r)
        return r

    def render(self):
        ws = self.ws
        ws["A1"] = f"{self.title} — {self.subtitle}"
        ws["A1"].font = font(bold=True, size=12)
        style_header_cell(ws.cell(row=2, column=1, value="項目"))
        style_header_cell(ws.cell(row=2, column=2, value="単位"))
        ws.row_dimensions[2].height = 30
        ws.cell(row=R_IDX, column=1, value="年度インデックス").font = font(size=9)
        for i in range(self.n):
            style_header_cell(ws.cell(row=2, column=self.fc + i, value=FY_LABELS[i]))
            ws.cell(row=R_IDX, column=self.fc + i, value=i).font = font(size=9, color="595959")
        super().render()
        if not self.total_col:
            return
        tc = self.fc + self.n
        ws.column_dimensions[col_letter(tc)].width = 13
        style_header_cell(ws.cell(row=2, column=tc, value="5年計\n(1〜5年目)"))
        for r in self.sum_rows:
            cell = ws.cell(row=r, column=tc, value=f"=SUM({col_letter(self.fc + 1)}{r}:"
                                                   f"{col_letter(self.fc + self.n - 1)}{r})")
            cell.number_format = ws.cell(row=r, column=self.fc).number_format
            cell.font = font(bold=True)
            cell.fill = TOTAL_FILL


def build_annual(wb, reg, ctx):
    s = AnnualSheet(wb, reg, ANNUAL, "5ヵ年計画（年度＝11月〜翌10月）")
    a = ctx.a
    s.section("会員")
    s.flow("new_total", "新規入会数", MEMBERS, ["new_total"], fmt="num1")
    for k, jp in COURSES:
        s.flow(f"new_{k}", f"　うち{jp}", MEMBERS, [f"new_{k}"], fmt="num1")
    s.flow("seikon_total", "成婚退会数", MEMBERS, ["seikon_total"], fmt="num1")
    s.flow("churn_total", "中途退会数", MEMBERS, ["churn_total"], fmt="num1")
    s.line("end_total", "期末在籍会員数", "人", s.mend(MEMBERS, "end_total"), fmt="num1")
    s.flow("billed_total", "延べ課金会員数（人・月）", MEMBERS, ["billed_total"], fmt="num1")
    util = reg.row(MEMBERS, "utilization")
    s.line("util_peak", "稼働率ピーク", "%",
           lambda i: f"=_xlfn.MAXIFS('{MEMBERS}'!${M_FIRST}${util}:${M_LAST}${util},"
                     f"'{MEMBERS}'!${M_FIRST}${R_FY}:${M_LAST}${R_FY},{s.idx(i)})", fmt="pct")
    s.section("損益計算書")
    for kind, label in (("join", "入会金"), ("monthly", "月会費"), ("seikon", "成婚料")):
        s.flow(f"rev_{kind}", f"　{label}", PL, [f"rev_{kind}_{k}" for k, _ in COURSES])
    s.flow("rev_misc", "　超過料・その他・返金", PL, ["rev_omiai", "rev_other", "refund"])
    s.flow("revenue", "売上高", PL, ["revenue"], total=True)
    s.flow("cogs", "売上原価（変動費）", PL, ["cogs"])
    s.flow("gross", "売上総利益", PL, ["gross"], total=True)
    s.flow("sga_officer", "　役員報酬・法定福利費", PL, ["s_officer", "s_welfare"])
    s.flow("sga_staff", "　スタッフ人件費", PL, ["s_staff"])
    s.flow("sga_ads", "　広告宣伝費", PL, ["s_ads"])
    s.flow("sga_fixed", "　その他固定費", PL, [f"s_{k}" for k, _ in FIXED_ITEMS])
    s.flow("sga_onetime", "　開業準備費用", PL, ["s_onetime"])
    s.flow("sga_amort", "　償却費", PL, ["s_amort"])
    s.flow("ct_total", "　租税公課（消費税）", PL, ["s_ct"])
    s.flow("sga", "販管費 合計", PL, ["sga"])
    s.flow("op_profit", "営業利益", PL, ["op_profit"], total=True)
    s.flow("subsidy", "営業外収益（補助金）", PL, ["subsidy"])
    s.flow("interest", "支払利息", PL, ["interest"])
    s.flow("ordinary", "経常利益（税引前）", PL, ["ordinary"], total=True)
    s.section("法人税等の計算（欠損金の繰越控除を反映）")
    prev = lambda key, i: "0" if i == 0 else s.ref(key, i - 1)  # noqa: E731
    s.line("loss_begin", "期首 繰越欠損金", "円", lambda i: f"={prev('loss_end', i)}")
    s.line("taxable", "課税所得", "円",
           lambda i: f"=MAX(0,{s.ref('ordinary', i)}-{s.ref('loss_begin', i)})")
    s.line("loss_end", "期末 繰越欠損金", "円",
           lambda i: f"=MAX(0,{s.ref('loss_begin', i)}-MAX(0,{s.ref('ordinary', i)}))"
                     f"+MAX(0,-{s.ref('ordinary', i)})")
    s.line("tax_income", "法人税・事業税等（所得割）", "円",
           lambda i: f"=ROUND({s.ref('taxable', i)}*{a('corp_tax_rate')},0)")
    s.line("tax_kintou", "法人住民税 均等割", "円", lambda i: f"={a('kintou')}")
    s.line("tax_total", "法人税等 合計", "円",
           lambda i: f"={s.ref('tax_income', i)}+{s.ref('tax_kintou', i)}", total=True)
    s.sum_rows.append(reg.row(ANNUAL, "tax_total"))
    s.flow("net_income", "当期純利益", PL, ["net_income"], total=True)
    s.section("キャッシュフロー")
    s.flow("cf_op", "営業CF", CF, ["cf_op"])
    s.flow("cf_inv", "投資CF", CF, ["cf_inv"])
    s.flow("cf_loan_in", "借入実行", CF, ["cf_loan_in"])
    s.flow("cf_repay", "借入元金返済", CF, ["cf_repay"])
    s.flow("cf_capital", "増資", CF, ["cf_capital"])
    s.flow("cf_net", "年間収支", CF, ["cf_net"], total=True)
    s.line("cash_end", "期末現預金", "円", s.mend(CF, "cash_end"), total=True)
    cash = reg.row(CF, "cash_end")
    s.line("cash_min", "期中最低現預金", "円",
           lambda i: f"=_xlfn.MINIFS('{CF}'!${M_FIRST}${cash}:${M_LAST}${cash},"
                     f"'{CF}'!${M_FIRST}${R_FY}:${M_LAST}${R_FY},{s.idx(i)})")
    s.section("貸借対照表（期末）")
    for key, label in (("bs_cash", "現金預金"), ("bs_deferred", "繰延資産"), ("bs_assets", "資産合計"),
                       ("bs_loan", "借入金"), ("bs_tax", "未払法人税等"), ("bs_ct", "未払消費税等"),
                       ("bs_liab", "負債合計"), ("bs_capital", "資本金等"), ("bs_retained", "繰越利益剰余金"),
                       ("bs_equity", "純資産合計"), ("bs_check", "貸借一致チェック（0）")):
        s.line(key, label, "円", s.mend(TB, key), total=key in ("bs_assets", "bs_liab", "bs_equity"))
    return s


def build_kpi(wb, reg, ctx):
    s = AnnualSheet(wb, reg, KPI, "経営指標（金融機関・経営者団体での説明用）", total_col=False)
    y = lambda key, i: s.ref(key, i, ANNUAL)  # noqa: E731
    div = lambda n, d: f"=IF({d}=0,0,{n}/{d})"  # noqa: E731
    u = lambda key: f"'{UNIT}'!$F${reg.row(UNIT, key)}"  # noqa: E731
    s.section("収益性")
    s.line("growth", "売上高成長率", "%",
           lambda i: "=0" if i == 0 else f"=IF({y('revenue', i - 1)}<=0,0,{y('revenue', i)}/{y('revenue', i - 1)}-1)",
           fmt="pct")
    for key, label, num in (("gm", "売上総利益率", "gross"), ("om", "営業利益率", "op_profit"),
                            ("rm", "経常利益率", "ordinary"), ("vr", "変動費率", "cogs")):
        s.line(key, label, "%", lambda i, n=num: div(y(n, i), y("revenue", i)), fmt="pct")
    s.section("損益分岐点")
    s.line("fixed", "固定費（販管費＋支払利息）", "円", lambda i: f"={y('sga', i)}+{y('interest', i)}")
    s.line("cm_rate", "限界利益率", "%", lambda i: f"=1-{s.ref('vr', i)}", fmt="pct")
    s.line("bep", "損益分岐点売上高", "円",
           lambda i: f"=IF({s.ref('cm_rate', i)}<=0,0,{s.ref('fixed', i)}/{s.ref('cm_rate', i)})")
    s.line("bep_ratio", "損益分岐点比率", "%", lambda i: div(s.ref("bep", i), y("revenue", i)), fmt="pct")
    s.line("safety", "安全余裕率", "%",
           lambda i: f"=IF({y('revenue', i)}=0,0,1-{s.ref('bep_ratio', i)})", fmt="pct")
    s.section("生産性・人件費")
    s.line("labor_share", "労働分配率（人件費÷粗利）", "%",
           lambda i: div(f"({y('sga_officer', i)}+{y('sga_staff', i)})", y("gross", i)), fmt="pct")
    s.section("会員・マーケティング")
    s.line("arpu", "会員1人あたり月間売上（ARPU）", "円", lambda i: div(y("revenue", i), y("billed_total", i)))
    s.line("seikon_rate", "成婚退会率（成婚÷退会）", "%",
           lambda i: div(y("seikon_total", i), f"({y('seikon_total', i)}+{y('churn_total', i)})"), fmt="pct")
    s.line("cpa_actual", "新規1人あたり広告費（実績CPA）", "円", lambda i: div(y("sga_ads", i), y("new_total", i)))
    s.line("ltv", "貢献利益LTV（加重平均・1人）", "円", lambda i: f"={u('ltv')}")
    s.line("ltv_cac", "LTV ÷ 広告CPA", "倍", lambda i: div(s.ref("ltv", i), s.ref("cpa_actual", i)), fmt="mult")
    s.section("安全性・返済能力")
    s.line("debt", "借入金残高（期末）", "円", lambda i: f"={y('bs_loan', i)}")
    s.line("repay_src", "返済原資（純利益＋償却費）", "円",
           lambda i: f"={y('net_income', i)}+{y('sga_amort', i)}")
    s.line("debt_years", "債務償還年数（借入金÷返済原資）", "年",
           lambda i: f"=IF({s.ref('repay_src', i)}<=0,0,{s.ref('debt', i)}/{s.ref('repay_src', i)})",
           fmt="years", note="0表示＝返済原資がマイナス（償還不能状態）。10年以内が目安。")
    s.line("repay_cover", "返済余力（返済原資−元金返済）", "円",
           lambda i: f"={s.ref('repay_src', i)}+{y('cf_repay', i)}")
    s.line("equity_ratio", "自己資本比率", "%", lambda i: div(y("bs_equity", i), y("bs_assets", i)), fmt="pct")
    s.line("cash_sales", "手元資金 月商倍率", "倍",
           lambda i: div(y("cash_end", i), f"({y('revenue', i)}/12)"), fmt="mult")
    s.line("cash_fixed", "手元資金 ÷ 月間固定費", "ヶ月",
           lambda i: div(y("cash_end", i), f"({s.ref('fixed', i)}/12)"), fmt="months")
    s.line("roa", "総資産利益率（ROA）", "%", lambda i: div(y("net_income", i), y("bs_assets", i)), fmt="pct")
    return s


def build_loan(wb, reg, ctx):
    ws = wb.create_sheet(LOAN)
    a = ctx.a
    ws["A1"] = "借入返済予定表（元金均等返済・据置期間中は利息のみ。最長120回まで表示）"
    ws["A1"].font = font(bold=True, size=12)
    blocks = ((1, 1), (2, 9))
    for n, c0 in blocks:
        params = [("金額", f"loan{n}_amount", "yen"), ("実行月", f"loan{n}_date", "date"),
                  ("年利", f"loan{n}_rate", "pct"), ("期間(月)", f"loan{n}_term", "int"),
                  ("据置(月)", f"loan{n}_grace", "int")]
        ws.cell(row=2, column=c0, value=f"借入{'①②'[n - 1]}").font = font(bold=True)
        for j, (lab, key, fmt) in enumerate(params):
            ws.cell(row=3, column=c0 + j, value=lab).font = font(size=9)
            cell = ws.cell(row=4, column=c0 + j, value=f"={a(key)}")
            cell.font = font(color=GREEN)
            cell.number_format = FMT[fmt]
        heads = ["回", "返済月", "期首残高", "元金", "利息", "返済額計", "期末残高"]
        for j, h in enumerate(heads):
            style_header_cell(ws.cell(row=6, column=c0 + j, value=h))
            ws.column_dimensions[col_letter(c0 + j)].width = 12
        L = lambda j: col_letter(c0 + j)  # noqa: E731
        amt, dt, rate, term, grace = (f"${L(j)}$4" for j in range(5))
        for k in range(1, 121):
            r = 6 + k
            ws.cell(row=r, column=c0, value=k).font = font(size=9)
            vals = [
                f"=EDATE(DATE(YEAR({dt}),MONTH({dt}),1),{L(0)}{r})",
                f"={amt}" if k == 1 else f"={L(6)}{r - 1}",
                f"=IF(OR({amt}=0,{L(0)}{r}>{term},{L(0)}{r}<={grace}),0,IF({L(0)}{r}={term},{L(2)}{r},"
                f"MIN({L(2)}{r},ROUNDDOWN({amt}/MAX(1,{term}-{grace}),0))))",
                f"=ROUND({L(2)}{r}*{rate}/12,0)",
                f"={L(3)}{r}+{L(4)}{r}",
                f"={L(2)}{r}-{L(3)}{r}",
            ]
            for j, v in enumerate(vals, start=1):
                cell = ws.cell(row=r, column=c0 + j, value=v)
                cell.font = font()
                cell.number_format = FMT["date" if j == 1 else "yen"]
        tot = 128
        ws.cell(row=tot, column=c0, value="合計").font = font(bold=True)
        for j in (3, 4, 5):
            cell = ws.cell(row=tot, column=c0 + j, value=f"=SUM({L(j)}7:{L(j)}126)")
            cell.font = font(bold=True)
            cell.number_format = FMT["yen"]
    ws.freeze_panes = "A7"
