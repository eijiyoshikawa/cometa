"""Unit economics (1-member cohort per course) and break-even sheets."""
from openpyxl.utils import get_column_letter as col_letter

from annual import UNIT, AnnualSheet
from inputs import ANNUAL
from monthly import COURSES
from xlsx_helpers import FMT, SECTION_FILL, TOTAL_FILL, font, style_header_cell

BEP = "損益分岐"
HORIZON = 60
GRID_TOP = 34
G_FIRST, G_LAST = "C", col_letter(2 + HORIZON)


def build_unit(wb, reg, ctx):
    ws = wb.create_sheet(UNIT)
    a = ctx.a
    ws["A1"] = "ユニットエコノミクス — 会員1人が入会してから退会するまでの期待収支（月次ハザードによるコホート計算）"
    ws["A1"].font = font(bold=True, size=12)
    ws["A2"] = "前提条件シートの採用値（価格ケース・シナリオ）で再計算されます。CPA は広告経由1入会あたりの獲得単価。"
    ws["A2"].font = font(size=9, italic=True)
    ws.column_dimensions["A"].width = 44
    ws.column_dimensions["B"].width = 9
    for c in "CDEF":
        ws.column_dimensions[c].width = 14
    for j, h in enumerate(["項目", "単位", "松", "竹", "梅", "加重平均\n(構成比)"], start=1):
        style_header_cell(ws.cell(row=4, column=j, value=h))
    ws.row_dimensions[4].height = 30

    grid = _build_grid(ws, reg, a)
    rows = _summary_rows(a, grid)
    r = 5
    for item in rows:
        if item[0] == "section":
            ws.cell(row=r, column=1, value=item[1]).font = font(bold=True)
            for c in range(1, 7):
                ws.cell(row=r, column=c).fill = SECTION_FILL
            r += 1
            continue
        key, label, unit, fmt, fn, total = item
        reg.rows[(UNIT, key)] = r
        ws.cell(row=r, column=1, value=label).font = font(bold=total)
        ws.cell(row=r, column=2, value=unit).font = font(size=9, color="595959")
        r += 1
    for item in rows:
        if item[0] == "section":
            continue
        key, label, unit, fmt, fn, total = item
        rr = reg.row(UNIT, key)
        for j, (ck, _) in enumerate(COURSES):
            cell = ws.cell(row=rr, column=3 + j, value=fn(ck, lambda k: f"{'CDE'[j]}{reg.row(UNIT, k)}"))
            cell.number_format = FMT[fmt]
            cell.font = font(bold=total)
        w = "+".join(f"{'CDE'[j]}{rr}*{a('mix_' + ck)}" for j, (ck, _) in enumerate(COURSES))
        cell = ws.cell(row=rr, column=6, value=f"={w}")
        cell.number_format = FMT[fmt]
        cell.font = font(bold=True)
        if total:
            for c in range(1, 7):
                ws.cell(row=rr, column=c).fill = TOTAL_FILL
    # ratios must not be mix-weighted: recompute from weighted totals
    for key, num, den in (("ltv_per_hour", "ltv", "hours"), ("ltv_cpa", "ltv", "cpa")):
        rr = reg.row(UNIT, key)
        ws.cell(row=rr, column=6, value=f"=IF(F{reg.row(UNIT, den)}=0,0,F{reg.row(UNIT, num)}/F{reg.row(UNIT, den)})")


def _build_grid(ws, reg, a):
    ws.cell(row=GRID_TOP - 1, column=1, value="コホート計算（1人が入会した場合の在籍確率。1ヶ月目=入会月）").font = font(bold=True)
    style_header_cell(ws.cell(row=GRID_TOP, column=1, value="経過月"))
    for k in range(1, HORIZON + 1):
        style_header_cell(ws.cell(row=GRID_TOP, column=2 + k, value=k))
        ws.column_dimensions[col_letter(2 + k)].width = 7 if k > 4 else 14
    grid = {}
    r = GRID_TOP + 1
    for ck, jp in COURSES:
        ws.cell(row=r, column=1, value=f"{jp}コース").font = font(bold=True)
        r += 1
        names = ["begin", "billed", "seikon", "churn", "end"]
        labels = ["月初在籍確率", "課金確率", "成婚退会確率", "中途退会確率", "月末在籍確率"]
        g = {n: r + j for j, n in enumerate(names)}
        grid[ck] = g
        for j, lab in enumerate(labels):
            ws.cell(row=r + j, column=1, value=lab).font = font(size=9)
        for k in range(1, HORIZON + 1):
            c = col_letter(2 + k)
            p = col_letter(1 + k)
            f = {
                "begin": "=0" if k == 1 else f"={p}{g['end']}",
                "billed": "=1" if k == 1 else f"={c}{g['begin']}",
                "seikon": "=0" if k < 4 else f"={c}{g['begin']}*{a('seikon_h_' + ck)}*{a('seikon_mult')}",
                "churn": f"={c}{g['begin']}*{a('churn_h_' + ck)}*{a('churn_mult')}",
                "end": "=1" if k == 1 else f"={c}{g['begin']}-{c}{g['seikon']}-{c}{g['churn']}",
            }
            for n in names:
                cell = ws.cell(row=g[n], column=2 + k, value=f[n])
                cell.number_format = "0.000"
                cell.font = font(size=9)
        r += len(names) + 1
    return grid


def _summary_rows(a, grid):
    def gsum(name):
        return lambda ck, ref: f"=SUM({G_FIRST}{grid[ck][name]}:{G_LAST}{grid[ck][name]})"

    def only(ck_target, expr):
        return lambda ck, ref: expr(ck, ref) if ck == ck_target else "=0"

    room = f"({a('room_rate')}+{a('transport_per_hour')})"
    consult = f"(1/{a('consult_conv')})*{a('consult_hours')}"
    return [
        ("section", "在籍と成婚"),
        ("p_seikon", "成婚退会する確率", "%", "pct", gsum("seikon"), False),
        ("p_churn", "中途退会する確率", "%", "pct", gsum("churn"), False),
        ("months", "期待課金月数（平均在籍月数）", "ヶ月", "num1", gsum("billed"), False),
        ("section", "売上（1人あたり期待値・税込）"),
        ("r_join", "入会金", "円", "yen", lambda ck, ref: f"={a('join_' + ck)}", False),
        ("r_monthly", "月会費", "円", "yen", lambda ck, ref: f"={a('monthly_' + ck)}*{ref('months')}", False),
        ("r_seikon", "成婚料", "円", "yen", lambda ck, ref: f"={a('seikon_' + ck)}*{ref('p_seikon')}", False),
        ("r_excess", "お見合い申込超過料", "円", "yen",
         only("ume", lambda ck, ref: f"={a('omiai_excess_cnt')}*{a('omiai_excess_fee')}*{ref('months')}"), False),
        ("r_refund", "入会金返金", "円", "yen",
         lambda ck, ref: f"=-{a('join_' + ck)}*{a('refund_rate')}*{ref('p_churn')}", False),
        ("r_total", "売上LTV", "円", "yen",
         lambda ck, ref: "=" + "+".join(ref(k) for k in ("r_join", "r_monthly", "r_seikon", "r_excess",
                                                          "r_refund")), True),
        ("section", "変動費（1人あたり期待値）"),
        ("c_ibj", "IBJ 費用", "円", "yen",
         lambda ck, ref: f"={a('ibj_reg_fee')}+{ref('months')}*({a('ibj_member_monthly')}+"
                         f"{a('ibj_omiai_cnt')}*{a('ibj_omiai_fee')})+{ref('p_seikon')}*{a('ibj_seikon_fee')}", False),
        ("c_perk", "特典原価（撮影・診断資料）", "円", "yen",
         lambda ck, ref: {"matsu": f"={a('photo_matsu')}+{a('diag_material')}",
                          "take": f"={a('photo_take')}", "ume": "=0"}[ck], False),
        ("c_room", "会場費・交通費", "円", "yen",
         lambda ck, ref: "=(" + (f"{ref('months')}*{a('f2f_hours_matsu')}+" if ck == "matsu" else "")
                         + f"{a('f2f_onboard')}+{consult}*{a('f2f_consult_share')})*{room}", False),
        ("c_payment", "決済手数料", "円", "yen",
         lambda ck, ref: f"=MAX(0,{ref('r_total')})*{a('payment_fee_rate')}", False),
        ("c_total", "変動費 合計", "円", "yen",
         lambda ck, ref: "=" + "+".join(ref(k) for k in ("c_ibj", "c_perk", "c_room", "c_payment")), True),
        ("section", "貢献利益と獲得効率"),
        ("ltv", "貢献利益LTV（売上LTV−変動費）", "円", "yen",
         lambda ck, ref: f"={ref('r_total')}-{ref('c_total')}", True),
        ("hours", "カウンセラー対応時間（1人・在籍期間合計・移動含む）", "時間", "num1",
         lambda ck, ref: f"={ref('months')}*{a('hours_' + ck)}+{a('onboard_hours')}"
                         + (f"+{a('onboard_extra_matsu')}" if ck == "matsu" else "") + f"+{consult}"
                         + "+(" + (f"{ref('months')}*{a('f2f_hours_matsu')}+" if ck == "matsu" else "")
                         + f"{a('f2f_onboard')}+{consult}*{a('f2f_consult_share')})*{a('travel_ratio')}", False),
        ("ltv_per_hour", "時間あたり貢献利益", "円", "yen",
         lambda ck, ref: f"=IF({ref('hours')}=0,0,{ref('ltv')}/{ref('hours')})", True),
        ("cpa", "獲得単価（CPA・採用値）", "円", "yen", lambda ck, ref: f"={a('cpa')}", False),
        ("ltv_cpa", "LTV ÷ CPA（3倍以上が目安）", "倍", "mult",
         lambda ck, ref: f"=IF({ref('cpa')}=0,0,{ref('ltv')}/{ref('cpa')})", True),
    ]


def build_bep(wb, reg, ctx):
    s = AnnualSheet(wb, reg, BEP, "会員数ベースの損益分岐（定常状態の近似）", total_col=False)
    y = lambda key, i: s.ref(key, i, ANNUAL)  # noqa: E731
    u = lambda key: f"'{UNIT}'!$F${reg.row(UNIT, key)}"  # noqa: E731
    s.section("損益ベース")
    s.line("fixed_m", "月間固定費（販管費−開業準備費−消費税＋支払利息）÷12", "円",
           lambda i: f"=({y('sga', i)}-{y('sga_onetime', i)}-{y('ct_total', i)}+{y('interest', i)})/12")
    s.line("ltv", "貢献利益LTV（加重平均・1人）", "円", lambda i: f"={u('ltv')}")
    s.line("need_new", "損益分岐に必要な新規入会数（月）", "人",
           lambda i: f"=IF({s.ref('ltv', i)}<=0,0,{s.ref('fixed_m', i)}/{s.ref('ltv', i)})", fmt="num1",
           total=True)
    s.line("months", "平均在籍月数（加重平均）", "ヶ月", lambda i: f"={u('months')}", fmt="num1")
    s.line("need_active", "損益分岐に必要な在籍会員数（定常）", "人",
           lambda i: f"={s.ref('need_new', i)}*{s.ref('months', i)}", fmt="num1", total=True)
    s.section("資金ベース（借入元金返済を含む）")
    s.line("repay_m", "月間元金返済", "円", lambda i: f"=-{y('cf_repay', i)}/12")
    s.line("need_new_cash", "資金収支均衡に必要な新規入会数（月）", "人",
           lambda i: f"=IF({s.ref('ltv', i)}<=0,0,({s.ref('fixed_m', i)}+{s.ref('repay_m', i)})/{s.ref('ltv', i)})",
           fmt="num1", total=True)
    s.section("計画との比較")
    s.line("plan_new", "計画上の新規入会数（月平均）", "人", lambda i: f"={y('new_total', i)}/12", fmt="num1")
    s.line("achieve", "損益分岐に対する計画の充足率", "%",
           lambda i: f"=IF({s.ref('need_new', i)}=0,0,{s.ref('plan_new', i)}/{s.ref('need_new', i)})", fmt="pct",
           total=True)
    s.line("officer_only", "参考：役員報酬35万円だけを賄う新規入会数（月）", "人",
           lambda i: f"=IF({s.ref('ltv', i)}<=0,0,({ctx.a('officer_salary')}+{ctx.a('officer_welfare')})/{s.ref('ltv', i)})",
           fmt="num1")
    return s
