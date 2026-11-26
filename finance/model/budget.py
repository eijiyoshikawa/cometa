"""予実管理 sheet: monthly budget (from the model) vs actuals (typed from the trial balance)."""
from datetime import date

from openpyxl.utils import get_column_letter as col_letter

from monthly import FIRST_COL, MEMBERS, PL, R_DATE
from xlsx_helpers import (BLUE, FMT, N_MONTHS, SECTION_FILL, TOTAL_FILL, YELLOW_FILL, font, month_date,
                          style_header_cell)

SHEET = "予実管理"
M_FIRST, M_LAST = col_letter(FIRST_COL), col_letter(FIRST_COL + N_MONTHS - 1)
ACT_TOP = 45  # header row of the actuals input table
ACT_FIRST, ACT_LAST = ACT_TOP + 1, ACT_TOP + N_MONTHS
TARGET = "$C$4"

# key, label, unit, budget terms [(sheet, row_key, sign)], actual column letter (None = computed)
ITEMS = [
    ("new", "新規入会数", "人", [(MEMBERS, "new_total", 1)], "B"),
    ("billed", "課金会員数（累計欄は延べ）", "人", [(MEMBERS, "billed_total", 1)], "C"),
    ("seikon", "成婚数", "人", [(MEMBERS, "seikon_total", 1)], "D"),
    ("r_join", "売上：初期費用", "円", [(PL, "rev_join_total", 1)], "E"),
    ("r_monthly", "売上：月会費", "円", [(PL, "rev_monthly_total", 1)], "F"),
    ("r_seikon", "売上：成婚料", "円", [(PL, "rev_seikon_total", 1)], "G"),
    ("r_other", "売上：その他・返金", "円", [(PL, "rev_omiai", 1), (PL, "rev_other", 1), (PL, "refund", 1)], "H"),
    ("revenue", "売上高 合計", "円", None, None),
    ("cogs", "変動費（売上原価）", "円", [(PL, "cogs", 1)], "I"),
    ("gross", "売上総利益", "円", None, None),
    ("people", "人件費（役員報酬・法定福利・スタッフ）", "円",
     [(PL, "s_officer", 1), (PL, "s_welfare", 1), (PL, "s_staff", 1)], "J"),
    ("ads", "広告宣伝費・販促（一時含む）", "円", [(PL, "s_ads", 1), (PL, "s_onetime", 1)], "K"),
    ("other_sga", "その他販管費", "円",
     [(PL, "sga", 1), (PL, "s_officer", -1), (PL, "s_welfare", -1), (PL, "s_staff", -1), (PL, "s_ads", -1),
      (PL, "s_onetime", -1)], "L"),
    ("sga", "販管費 合計", "円", None, None),
    ("op", "営業利益", "円", None, None),
]
COMPUTED = {"revenue": ["r_join", "r_monthly", "r_seikon", "r_other"], "gross": ["revenue", "-cogs"],
            "sga": ["people", "ads", "other_sga"], "op": ["gross", "-sga"]}


def build_budget(wb, reg):
    ws = wb.create_sheet(SHEET)
    ws["A1"] = "予実管理 — 予算（本モデルの採用シナリオ）と実績（試算表から入力）の差異分析"
    ws["A1"].font = font(bold=True, size=12)
    ws["A2"] = (f"使い方: ①{ACT_TOP}行目以降の実績入力表に月次実績を入力（青字・黄色セル） ②C4 に対象月を入力 "
                "③当月・年度累計の差異と、数量要因／単価要因の分解が自動計算されます。")
    ws["A2"].font = font(size=9, italic=True)
    ws.column_dimensions["A"].width = 36
    for c in "BCDEFGHIJKL":
        ws.column_dimensions[c].width = 13
    ws["A4"] = "対象月（入力）"
    ws["A4"].font = font(bold=True)
    c = ws[TARGET.replace("$", "")]
    c.value = date(2027, 12, 1)
    c.font = font(color=BLUE, bold=True)
    c.fill = YELLOW_FILL
    c.number_format = FMT["date"]
    ws["D4"] = '="年度開始: "&TEXT(DATE(YEAR(C4)-IF(MONTH(C4)<11,1,0),11,1),"yyyy/mm")'
    ws["D4"].font = font(size=9)
    rows = _analysis(ws, reg)
    _decomposition(ws, rows, start=rows["op"] + 3)
    _actuals_table(ws)
    ws.freeze_panes = "B7"


def _budget_expr(reg, terms, ytd):
    tgt = f"DATE(YEAR({TARGET}),MONTH({TARGET}),1)"
    fy0 = f"DATE(YEAR({TARGET})-IF(MONTH({TARGET})<11,1,0),11,1)"
    parts = []
    for sheet, key, sign in terms:
        r = reg.row(sheet, key)
        rng = f"'{sheet}'!${M_FIRST}${r}:${M_LAST}${r}"
        drow = f"'{sheet}'!${M_FIRST}${R_DATE}:${M_LAST}${R_DATE}"
        if ytd:
            e = f'SUMIFS({rng},{drow},">="&{fy0},{drow},"<="&{tgt})'
        else:
            e = f"IFERROR(INDEX({rng},MATCH({tgt},{drow},0)),0)"
        parts.append(("-" if sign < 0 else "+") + e)
    return "=" + "".join(parts).lstrip("+")


def _actual_expr(col, ytd):
    tgt = f"DATE(YEAR({TARGET}),MONTH({TARGET}),1)"
    fy0 = f"DATE(YEAR({TARGET})-IF(MONTH({TARGET})<11,1,0),11,1)"
    vals = f"${col}${ACT_FIRST}:${col}${ACT_LAST}"
    dates = f"$A${ACT_FIRST}:$A${ACT_LAST}"
    if ytd:
        return f'=SUMIFS({vals},{dates},">="&{fy0},{dates},"<="&{tgt})'
    return f"=IFERROR(INDEX({vals},MATCH({tgt},{dates},0))*1,0)"


def _analysis(ws, reg):
    heads = ["項目", "単位", "当月 予算", "当月 実績", "差異", "達成率", "年度累計 予算", "年度累計 実績", "差異", "達成率"]
    for j, h in enumerate(heads, start=1):
        style_header_cell(ws.cell(row=6, column=j, value=h))
    ws.row_dimensions[6].height = 30
    rows = {}
    r = 7
    for key, label, unit, terms, col in ITEMS:
        rows[key] = r
        r += 1
    for key, label, unit, terms, col in ITEMS:
        r = rows[key]
        total = terms is None
        ws.cell(row=r, column=1, value=label).font = font(bold=total)
        ws.cell(row=r, column=2, value=unit).font = font(size=9, color="595959")
        for base, ytd in ((3, False), (7, True)):
            if terms is None:
                b = "=" + "".join(("-" if k.startswith("-") else "+") + f"{col_letter(base)}{rows[k.lstrip('-')]}"
                                  for k in COMPUTED[key]).lstrip("+")
                act = "=" + "".join(("-" if k.startswith("-") else "+") + f"{col_letter(base + 1)}{rows[k.lstrip('-')]}"
                                    for k in COMPUTED[key]).lstrip("+")
            else:
                b, act = _budget_expr(reg, terms, ytd), _actual_expr(col, ytd)
            bc, ac = col_letter(base), col_letter(base + 1)
            vals = [b, act, f"={ac}{r}-{bc}{r}", f"=IF({bc}{r}=0,0,{ac}{r}/{bc}{r})"]
            for j, v in enumerate(vals):
                cell = ws.cell(row=r, column=base + j, value=v)
                cell.number_format = FMT["pct" if j == 3 else ("num1" if unit == "人" else "yen")]
                cell.font = font(bold=total)
                if total:
                    cell.fill = TOTAL_FILL
    return rows


def _decomposition(ws, rows, start):
    ws.cell(row=start, column=1, value="売上差異の要因分解（当月）").font = font(bold=True)
    for c in range(1, 11):
        ws.cell(row=start, column=c).fill = SECTION_FILL
    heads = ["売上区分", "件数の基準", "予算単価", "実績単価", "数量要因", "単価要因", "合計（=差異）", "検算"]
    for j, h in enumerate(heads, start=1):
        style_header_cell(ws.cell(row=start + 1, column=j, value=h))
    pairs = [("初期費用", "r_join", "new"), ("月会費", "r_monthly", "billed"), ("成婚料", "r_seikon", "seikon")]
    for k, (label, rev, qty) in enumerate(pairs):
        r = start + 2 + k
        R, Q = rows[rev], rows[qty]
        vals = [label, f"=A{Q}", f"=IF(C{Q}=0,0,C{R}/C{Q})", f"=IF(D{Q}=0,0,D{R}/D{Q})",
                f"=(D{Q}-C{Q})*C{r}", f"=(D{r}-C{r})*D{Q}", f"=E{r}+F{r}", f"=ROUND(G{r}-E{R},0)"]
        for j, v in enumerate(vals, start=1):
            cell = ws.cell(row=r, column=j, value=v)
            cell.font = font()
            if j >= 3:
                cell.number_format = FMT["yen"]
    note = start + 6
    ws.cell(row=note, column=1, value="タイミング要因の見方: 当月の達成率と年度累計の達成率の差が大きい項目は、計上時期のずれ（成婚・入会の前倒し／後ずれ）を疑う。"
            "検算列が0でない場合は、予算件数が0の月（単価が算出できない）または返金等の件数外要因。").font = font(size=9, italic=True)
    ws.cell(row=note + 1, column=1, value="翌月以降のアクション・修正方針（自由記入）").font = font(bold=True)
    cell = ws.cell(row=note + 2, column=1)
    cell.fill = YELLOW_FILL
    ws.merge_cells(start_row=note + 2, start_column=1, end_row=note + 4, end_column=10)


def _actuals_table(ws):
    ws.cell(row=ACT_TOP - 1, column=1, value="実績入力表（試算表・会員管理台帳から月次で転記。税込）").font = font(bold=True)
    heads = ["年月", "新規入会数", "課金会員数", "成婚数", "売上:初期費用", "売上:月会費", "売上:成婚料",
             "売上:その他・返金", "変動費", "人件費", "広告・販促", "その他販管費"]
    for j, h in enumerate(heads, start=1):
        style_header_cell(ws.cell(row=ACT_TOP, column=j, value=h))
    for i in range(N_MONTHS):
        r = ACT_FIRST + i
        d = ws.cell(row=r, column=1, value=month_date(i))
        d.number_format = FMT["date"]
        d.font = font(size=9)
        for j in range(2, len(heads) + 1):
            cell = ws.cell(row=r, column=j)
            cell.font = font(color=BLUE)
            cell.fill = YELLOW_FILL
            cell.number_format = FMT["num1" if j <= 4 else "yen"]
