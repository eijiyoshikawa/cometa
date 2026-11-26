"""Monthly sheets: 会員推移 / 月次PL / 月次CF / 月次試算表."""
from openpyxl.styles import Alignment

from inputs import OT_FIRST, ONETIME, ANNUAL
from xlsx_helpers import (FMT, FY_LABELS, N_MONTHS, OPEN_INDEX, TimeSheet, font, month_date,
                          style_header_cell)

MEMBERS, PL, CF, TB, LOAN = "会員推移", "月次PL", "月次CF", "月次試算表", "借入返済表"
COURSES = [("matsu", "松"), ("take", "竹"), ("ume", "梅")]
FIRST_COL = 3
HEADER_ROWS = 6
R_DATE, R_M, R_FY, R_OP = 3, 4, 5, 6


class MonthlySheet(TimeSheet):
    def __init__(self, wb, reg, title, subtitle):
        super().__init__(wb, reg, title, N_MONTHS, FIRST_COL, HEADER_ROWS)
        self.subtitle = subtitle

    def h(self, row, i):
        return f"{self.col(i)}${row}"

    def date(self, i):
        return self.h(R_DATE, i)

    def fy(self, i):
        return self.h(R_FY, i)

    def op(self, i):
        return self.h(R_OP, i)

    def render(self):
        ws = self.ws
        ws["A1"] = f"{self.title} — {self.subtitle}"
        ws["A1"].font = font(bold=True, size=12)
        labels = {2: "年度", R_DATE: "年月", R_M: "月インデックス", R_FY: "年度インデックス", R_OP: "営業月（開業=1）"}
        for r, lab in labels.items():
            ws.cell(row=r, column=1, value=lab).font = font(size=9, bold=(r == R_DATE))
        for i in range(self.n):
            c = FIRST_COL + i
            fy = (i + 0) // 12
            ws.cell(row=2, column=c, value=FY_LABELS[fy].split("\n")[0]).font = font(size=9)
            d = ws.cell(row=R_DATE, column=c, value=month_date(i))
            style_header_cell(d)
            d.number_format = FMT["date"]
            for r, v in ((R_M, i), (R_FY, fy), (R_OP, max(0, i - OPEN_INDEX + 1))):
                cell = ws.cell(row=r, column=c, value=v)
                cell.font = font(size=9, color="595959")
                cell.alignment = Alignment(horizontal="center")
        super().render()


def _prev(sheet, key, i, first="0"):
    return first if i == 0 else sheet.ref(key, i - 1)


def build_members(wb, reg, ctx):
    s = MonthlySheet(wb, reg, MEMBERS, "会員数の推移（入会・成婚退会・中途退会）")
    a = ctx.a
    s.section("新規入会")
    s.line("new_org", "自然流入（SNS・紹介・IBJ経由）", "人",
           lambda i: f"=IF({s.op(i)}=0,0,{ctx.fy('organic_new', s.fy(i))}"
                     f"*MIN(1,{s.op(i)}/{a('ramp_months')})*{a('new_mult')})", fmt="num1")
    s.line("new_ads", "広告経由", "人",
           lambda i: f"=IF({s.op(i)}=0,0,{ctx.fy('ad_budget', s.fy(i))}/{a('cpa')})", fmt="num1")
    s.line("new_total", "新規入会 合計", "人",
           lambda i: f"={s.ref('new_org', i)}+{s.ref('new_ads', i)}", fmt="num1", total=True)
    for key, jp in COURSES:
        s.line(f"new_{key}", f"　うち{jp}", "人",
               lambda i, k=key: f"={s.ref('new_total', i)}*{a('mix_' + k)}", fmt="num1")
    for key, jp in COURSES:
        s.section(f"{jp}コース")
        s.line(f"begin_{key}", "月初在籍", "人",
               lambda i, k=key: f"={_prev(s, 'end_' + k, i)}", fmt="num1")
        s.line(f"seikon_{key}", "成婚退会", "人", lambda i, k=key: _seikon(s, a, k, i), fmt="num1")
        s.line(f"churn_{key}", "中途退会", "人",
               lambda i, k=key: f"={s.ref('begin_' + k, i)}*{a('churn_h_' + k)}*{a('churn_mult')}",
               fmt="num1")
        s.line(f"end_{key}", "月末在籍", "人",
               lambda i, k=key: f"={s.ref('begin_' + k, i)}+{s.ref('new_' + k, i)}"
                                f"-{s.ref('seikon_' + k, i)}-{s.ref('churn_' + k, i)}", fmt="num1",
               total=True)
        s.line(f"billed_{key}", "課金対象（月初在籍＋当月入会）", "人",
               lambda i, k=key: f"={s.ref('begin_' + k, i)}+{s.ref('new_' + k, i)}", fmt="num1")
    s.section("合計・稼働")
    for key, label in (("seikon", "成婚退会 合計"), ("churn", "中途退会 合計"),
                       ("end", "月末在籍 合計"), ("billed", "課金対象 合計")):
        s.line(f"{key}_total", label, "人",
               lambda i, k=key: "=" + "+".join(s.ref(f"{k}_{c}", i) for c, _ in COURSES),
               fmt="num1", total=(key == "end"))
    s.line("consults", "無料相談件数", "件",
           lambda i: f"={s.ref('new_total', i)}/{a('consult_conv')}", fmt="num1")
    s.line("f2f_hours", "対面時間（会場費の対象）", "時間",
           lambda i: f"={s.ref('billed_matsu', i)}*{a('f2f_hours_matsu')}"
                     f"+{s.ref('new_total', i)}*{a('f2f_onboard')}"
                     f"+{s.ref('consults', i)}*{a('consult_hours')}*{a('f2f_consult_share')}",
           fmt="num1")
    s.line("hours_need", "必要対応時間", "時間", lambda i: _hours(s, a, i), fmt="num1")
    s.line("capacity", "対応可能時間", "時間",
           lambda i: f"={ctx.fy('counselors', s.fy(i))}*{a('capacity_hours')}", fmt="num1")
    s.line("utilization", "稼働率（100%超は増員が必要）", "%",
           lambda i: f"=IF({s.ref('capacity', i)}=0,0,{s.ref('hours_need', i)}/{s.ref('capacity', i)})",
           fmt="pct", total=True)
    s.line("cum_seikon", "累計成婚数", "人",
           lambda i: f"={_prev(s, 'cum_seikon', i)}+{s.ref('seikon_total', i)}", fmt="num1")
    s.line("cum_churn", "累計中途退会数", "人",
           lambda i: f"={_prev(s, 'cum_churn', i)}+{s.ref('churn_total', i)}", fmt="num1")
    s.line("seikon_ratio", "成婚退会率（累計成婚÷累計退会）", "%",
           lambda i: f"=IF({s.ref('cum_seikon', i)}+{s.ref('cum_churn', i)}=0,0,"
                     f"{s.ref('cum_seikon', i)}/({s.ref('cum_seikon', i)}+{s.ref('cum_churn', i)}))",
           fmt="pct")
    return s


def _seikon(s, a, k, i):
    lags = "".join(f"-{s.ref('new_' + k, i - j)}" for j in (1, 2) if i - j >= 0)
    return (f"=MAX(0,{s.ref('begin_' + k, i)}{lags})"
            f"*{a('seikon_h_' + k)}*{a('seikon_mult')}")


def _hours(s, a, i):
    per = "+".join(f"{s.ref('billed_' + k, i)}*{a('hours_' + k)}" for k, _ in COURSES)
    return (f"={per}+{s.ref('new_total', i)}*{a('onboard_hours')}"
            f"+{s.ref('new_matsu', i)}*{a('onboard_extra_matsu')}"
            f"+{s.ref('consults', i)}*{a('consult_hours')}")


FIXED_ITEMS = [("office", "地代家賃（事務所・バーチャルオフィス）"), ("ibj_agency_monthly", "IBJ 月会費"),
               ("tools", "システム・ツール費"), ("web_maint", "Web/SNS 運用費"), ("comm", "通信費"),
               ("accounting", "支払報酬（税理士等）"), ("insurance", "保険料"),
               ("training", "研修・資格維持費"), ("misc", "消耗品・雑費・交際費")]
TAXABLE_FIXED = ["office", "ibj_agency_monthly", "tools", "web_maint", "comm", "accounting",
                 "training", "misc"]


def build_pl(wb, reg, ctx):
    s = MonthlySheet(wb, reg, PL, "月次損益計画（税込経理・円）")
    a, m = ctx.a, lambda key, i: s.ref(key, i, MEMBERS)
    s.section("売上高")
    for kind, label, mem in (("join", "入会金", "new"), ("monthly", "月会費", "billed"),
                             ("seikon", "成婚料", "seikon")):
        for key, jp in COURSES:
            s.line(f"rev_{kind}_{key}", f"{label} {jp}", "円",
                   lambda i, k=key, kd=kind, mm=mem: f"={m(f'{mm}_{k}', i)}*{a(f'{kd}_{k}')}")
    s.line("rev_omiai", "お見合い申込超過料（梅）", "円",
           lambda i: f"={m('billed_ume', i)}*{a('omiai_excess_cnt')}*{a('omiai_excess_fee')}")
    s.line("rev_other", "その他売上（イメコン単体等）", "円",
           lambda i: f"=IF({s.op(i)}=0,0,{ctx.fy('other_rev', s.fy(i))})")
    s.line("refund", "入会金返金（中途解約清算）", "円",
           lambda i: "=-(" + "+".join(f"{m('churn_' + k, i)}*{a('join_' + k)}" for k, _ in COURSES)
                     + f")*{a('refund_rate')}")
    s.line("revenue", "売上高 合計", "円", lambda i: _sum_rows(s, i, [
        f"rev_{kd}_{k}" for kd in ("join", "monthly", "seikon") for k, _ in COURSES]
        + ["rev_omiai", "rev_other", "refund"]), total=True)
    s.section("売上原価（変動費）")
    s.line("c_ibj_reg", "IBJ 会員登録料", "円", lambda i: f"={m('new_total', i)}*{a('ibj_reg_fee')}")
    s.line("c_ibj_member", "IBJ 会員月額費用", "円",
           lambda i: f"={m('billed_total', i)}*{a('ibj_member_monthly')}")
    s.line("c_ibj_seikon", "IBJ 成婚時費用", "円",
           lambda i: f"={m('seikon_total', i)}*{a('ibj_seikon_fee')}")
    s.line("c_ibj_omiai", "IBJ お見合い料", "円",
           lambda i: f"={m('billed_total', i)}*{a('ibj_omiai_cnt')}*{a('ibj_omiai_fee')}")
    s.line("c_photo", "撮影原価（特典）", "円",
           lambda i: f"={m('new_matsu', i)}*{a('photo_matsu')}+{m('new_take', i)}*{a('photo_take')}")
    s.line("c_diag", "診断資料・教材原価", "円", lambda i: f"={m('new_matsu', i)}*{a('diag_material')}")
    s.line("c_room", "会場費（レンタル個室）", "円", lambda i: f"={m('f2f_hours', i)}*{a('room_rate')}")
    s.line("c_transport", "旅費交通費（対面）", "円",
           lambda i: f"={m('f2f_hours', i)}*{a('transport_per_hour')}")
    s.line("c_payment", "決済手数料", "円",
           lambda i: f"=MAX(0,{s.ref('revenue', i)})*{a('payment_fee_rate')}")
    cogs_keys = ["c_ibj_reg", "c_ibj_member", "c_ibj_seikon", "c_ibj_omiai", "c_photo", "c_diag",
                 "c_room", "c_transport", "c_payment"]
    s.line("cogs", "売上原価 合計", "円", lambda i: _sum_rows(s, i, cogs_keys), total=True)
    s.line("gross", "売上総利益（粗利）", "円",
           lambda i: f"={s.ref('revenue', i)}-{s.ref('cogs', i)}", total=True)
    s.line("gross_margin", "粗利率", "%",
           lambda i: f"=IF({s.ref('revenue', i)}=0,0,{s.ref('gross', i)}/{s.ref('revenue', i)})",
           fmt="pct")
    _build_sga(s, ctx)
    _build_below_op(s, ctx)
    return s


def _build_sga(s, ctx):
    a = ctx.a
    on = f"{{d}}>={a('salary_start')}"
    s.section("販売費及び一般管理費（固定費）")
    s.line("s_officer", "役員報酬", "円",
           lambda i: f"=IF({on.format(d=s.date(i))},{a('officer_salary')},0)")
    s.line("s_welfare", "法定福利費（役員分）", "円",
           lambda i: f"=IF({on.format(d=s.date(i))},{a('officer_welfare')},0)")
    s.line("s_staff", "スタッフ人件費", "円",
           lambda i: f"=IF({s.op(i)}=0,0,{ctx.fy('staff_cost', s.fy(i))})")
    s.line("s_ads", "広告宣伝費（運用広告）", "円",
           lambda i: f"=IF({s.op(i)}=0,0,{ctx.fy('ad_budget', s.fy(i))})")
    for key, label in FIXED_ITEMS:
        s.line(f"s_{key}", label, "円",
               lambda i, k=key: f"=IF({s.date(i)}>={a('fixed_start')},{ctx.fy(k, s.fy(i))},0)")
    nxt = "EDATE({d},1)"
    s.line("s_onetime", "開業準備費用（一時項目）", "円",
           lambda i: f"=SUMIFS({ctx.ot('C')},{ctx.ot('D')},\"費用\",{ctx.ot('B')},\">=\"&{s.date(i)},"
                     f"{ctx.ot('B')},\"<\"&{nxt.format(d=s.date(i))})")
    s.line("s_amort", "繰延資産償却費（IBJ加盟金等）", "円",
           lambda i: f"=SUMIFS({ctx.ot('C')},{ctx.ot('D')},\"繰延資産\",{ctx.ot('B')},\"<\"&"
                     f"{nxt.format(d=s.date(i))},{ctx.ot('E')},\">\"&{s.date(i)})/60")
    taxable = ["cogs", "s_ads", "s_onetime"] + [f"s_{k}" for k in TAXABLE_FIXED]
    s.line("s_ct", "租税公課（消費税納付額・税込経理）", "円",
           lambda i: f"={ctx.fy('ct_taxable', s.fy(i))}*({s.ref('revenue', i)}-("
                     + "+".join(s.ref(k, i) for k in taxable) + f"))*{a('ct_rate')}",
           note="課税事業者の年度のみ。簡易計算（売上の消費税−課税仕入の消費税）。")
    sga = ["s_officer", "s_welfare", "s_staff", "s_ads"] + [f"s_{k}" for k, _ in FIXED_ITEMS] + [
        "s_onetime", "s_amort", "s_ct"]
    s.line("sga", "販管費 合計", "円", lambda i: _sum_rows(s, i, sga), total=True)
    s.line("op_profit", "営業利益", "円", lambda i: f"={s.ref('gross', i)}-{s.ref('sga', i)}", total=True)


def _build_below_op(s, ctx):
    loan = lambda col: f"'{LOAN}'!${col}$7:${col}$126"  # noqa: E731
    s.section("営業外損益・税金")
    s.line("subsidy", "補助金収入（営業外収益）", "円",
           lambda i: f"=SUMIFS({ctx.ot('C')},{ctx.ot('D')},\"補助金収入\",{ctx.ot('B')},\">=\"&{s.date(i)},"
                     f"{ctx.ot('B')},\"<\"&EDATE({s.date(i)},1))")
    s.line("interest", "支払利息", "円",
           lambda i: "=" + "+".join(
               f"SUMIFS({loan(c_int)},{loan(c_dt)},{s.date(i)})" for c_dt, c_int in (("B", "E"), ("J", "M"))))
    s.line("ordinary", "経常利益（税引前）", "円",
           lambda i: f"={s.ref('op_profit', i)}+{s.ref('subsidy', i)}-{s.ref('interest', i)}", total=True)
    s.line("corp_tax", "法人税・住民税及び事業税（期末月に計上）", "円",
           lambda i: f"=IF(MONTH({s.date(i)})=10,INDEX('{ANNUAL}'!$C${s.reg.row(ANNUAL, 'tax_total')}:"
                     f"$H${s.reg.row(ANNUAL, 'tax_total')},1+{s.fy(i)}),0)")
    s.line("net_income", "当期純利益", "円",
           lambda i: f"={s.ref('ordinary', i)}-{s.ref('corp_tax', i)}", total=True)


def _sum_rows(s, i, keys):
    return "=" + "+".join(s.ref(k, i) for k in keys)


def build_cf(wb, reg, ctx):
    s = MonthlySheet(wb, reg, CF, "月次資金繰り表（円）")
    a, p = ctx.a, lambda key, i: s.ref(key, i, PL)
    ann = lambda key: f"'{ANNUAL}'!$C${s.reg.row(ANNUAL, key)}:$H${s.reg.row(ANNUAL, key)}"  # noqa: E731
    loan = lambda col: f"'{LOAN}'!${col}$7:${col}$126"  # noqa: E731
    paid = "IF(AND(MONTH({d})=12,{fy}>=1),INDEX({rng},{fy}),0)"
    s.section("営業キャッシュフロー")
    s.line("cf_ni", "当期純利益", "円", lambda i: f"={p('net_income', i)}")
    s.line("cf_amort", "（加算）償却費", "円", lambda i: f"={p('s_amort', i)}")
    s.line("cf_tax_acc", "（加算）法人税等 計上額", "円", lambda i: f"={p('corp_tax', i)}")
    s.line("cf_tax_paid", "（減算）法人税等 納付額（期末2ヶ月後）", "円",
           lambda i: "=-" + paid.format(d=s.date(i), fy=s.fy(i), rng=ann("tax_total")))
    s.line("cf_ct_acc", "（加算）消費税 計上額", "円", lambda i: f"={p('s_ct', i)}")
    s.line("cf_ct_paid", "（減算）消費税 納付額（期末2ヶ月後）", "円",
           lambda i: "=-" + paid.format(d=s.date(i), fy=s.fy(i), rng=ann("ct_total")))
    s.line("cf_op", "営業CF 計", "円", lambda i: _sum_rows(s, i, [
        "cf_ni", "cf_amort", "cf_tax_acc", "cf_tax_paid", "cf_ct_acc", "cf_ct_paid"]), total=True)
    s.section("投資キャッシュフロー")
    s.line("cf_capex", "繰延資産の支出（IBJ加盟金等）", "円",
           lambda i: f"=-SUMIFS({ctx.ot('C')},{ctx.ot('D')},\"繰延資産\",{ctx.ot('B')},\">=\"&{s.date(i)},"
                     f"{ctx.ot('B')},\"<\"&EDATE({s.date(i)},1))")
    s.line("cf_inv", "投資CF 計", "円", lambda i: f"={s.ref('cf_capex', i)}", total=True)
    s.section("財務キャッシュフロー")
    draw = "IF(AND(YEAR({d})=YEAR({dt}),MONTH({d})=MONTH({dt})),{amt},0)"
    s.line("cf_loan_in", "借入実行", "円", lambda i: "=" + "+".join(
        draw.format(d=s.date(i), dt=a(f"loan{n}_date"), amt=a(f"loan{n}_amount")) for n in (1, 2)))
    s.line("cf_repay", "借入元金返済", "円", lambda i: "=-(" + "+".join(
        f"SUMIFS({loan(c_p)},{loan(c_d)},{s.date(i)})" for c_d, c_p in (("B", "D"), ("J", "L"))) + ")")
    s.line("cf_capital", "増資・資本注入", "円",
           lambda i: f"=IF(MONTH({s.date(i)})=11,{ctx.fy('capital_in', s.fy(i))},0)")
    s.line("cf_fin", "財務CF 計", "円",
           lambda i: _sum_rows(s, i, ["cf_loan_in", "cf_repay", "cf_capital"]), total=True)
    s.section("現預金残高")
    s.line("cf_net", "当月収支", "円",
           lambda i: _sum_rows(s, i, ["cf_op", "cf_inv", "cf_fin"]), total=True)
    s.line("cash_begin", "月初残高", "円",
           lambda i: f"={a('opening_cash')}" if i == 0 else f"={s.ref('cash_end', i - 1)}")
    s.line("cash_end", "月末残高", "円",
           lambda i: f"={s.ref('cash_begin', i)}+{s.ref('cf_net', i)}", total=True)
    s.line("cash_months", "月末残高 ÷ 当月固定費（月数）", "ヶ月",
           lambda i: f"=IF({p('sga', i)}<=0,0,{s.ref('cash_end', i)}/{p('sga', i)})", fmt="months",
           note="Finance Agent 基準: 2ヶ月を下回ると資金ショート警戒")
    s.line("cash_alert", "資金警告（1=残高マイナス）", "0/1",
           lambda i: f"=IF({s.ref('cash_end', i)}<0,1,0)", fmt="int")
    return s


def build_tb(wb, reg, ctx):
    s = MonthlySheet(wb, reg, TB, "月次試算表（貸借対照表＝月末残高／損益計算書＝期首からの累計）")
    a = ctx.a
    c, p = (lambda key, i: s.ref(key, i, CF)), (lambda key, i: s.ref(key, i, PL))
    run = lambda key, i, expr: (f"={expr}" if i == 0 else f"={s.ref(key, i - 1)}+{expr}")  # noqa: E731
    s.section("貸借対照表（資産）")
    s.line("bs_cash", "現金預金", "円", lambda i: f"={c('cash_end', i)}")
    s.line("bs_deferred", "繰延資産（IBJ加盟金等・償却後）", "円",
           lambda i: run("bs_deferred", i, f"-{c('cf_capex', i)}-{p('s_amort', i)}"))
    s.line("bs_assets", "資産合計", "円",
           lambda i: f"={s.ref('bs_cash', i)}+{s.ref('bs_deferred', i)}", total=True)
    s.section("貸借対照表（負債・純資産）")
    s.line("bs_loan", "借入金", "円",
           lambda i: run("bs_loan", i, f"{c('cf_loan_in', i)}+{c('cf_repay', i)}"))
    s.line("bs_tax", "未払法人税等", "円",
           lambda i: run("bs_tax", i, f"{c('cf_tax_acc', i)}+{c('cf_tax_paid', i)}"))
    s.line("bs_ct", "未払消費税等", "円",
           lambda i: run("bs_ct", i, f"{c('cf_ct_acc', i)}+{c('cf_ct_paid', i)}"))
    s.line("bs_liab", "負債合計", "円",
           lambda i: _sum_rows(s, i, ["bs_loan", "bs_tax", "bs_ct"]), total=True)
    s.line("bs_capital", "資本金等（期首資金＋増資）", "円",
           lambda i: (f"={a('opening_cash')}+{c('cf_capital', i)}" if i == 0
                      else f"={s.ref('bs_capital', i - 1)}+{c('cf_capital', i)}"))
    s.line("bs_retained", "繰越利益剰余金", "円", lambda i: run("bs_retained", i, p("net_income", i)))
    s.line("bs_equity", "純資産合計", "円",
           lambda i: f"={s.ref('bs_capital', i)}+{s.ref('bs_retained', i)}", total=True)
    s.line("bs_check", "貸借一致チェック（0であること）", "円",
           lambda i: f"=ROUND({s.ref('bs_assets', i)}-{s.ref('bs_liab', i)}-{s.ref('bs_equity', i)},0)")
    s.section("損益計算書（期首からの累計）")
    for key, label in (("revenue", "売上高"), ("cogs", "売上原価"), ("gross", "売上総利益"),
                       ("sga", "販管費"), ("op_profit", "営業利益"), ("subsidy", "営業外収益"),
                       ("interest", "支払利息"), ("ordinary", "経常利益"), ("corp_tax", "法人税等"),
                       ("net_income", "当期純利益")):
        s.line(f"ytd_{key}", label, "円",
               lambda i, k=key: f"=SUMIFS({s.row_range(k, PL)},${s.first_last()[0]}${R_FY}:"
                                f"${s.first_last()[1]}${R_FY},{s.fy(i)},${s.first_last()[0]}${R_M}:"
                                f"${s.first_last()[1]}${R_M},\"<=\"&{s.h(R_M, i)})",
               total=key in ("op_profit", "ordinary", "net_income"))
    return s
