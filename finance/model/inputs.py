"""Input sheets: 前提条件 / 年度別前提 / 初期投資・一時項目 (+ shared context)."""
from openpyxl.comments import Comment
from openpyxl.styles import Alignment

import assumptions as A
from xlsx_helpers import (BLUE, FMT, FY_LABELS, N_FY, SECTION_FILL, YELLOW_FILL, font,
                          style_header_cell)

ASSUMP = "前提条件"
BYFY = "年度別前提"
ONETIME = "初期投資・一時項目"
ANNUAL = "年次計画"
OT_FIRST, OT_LAST = 5, 40  # one-time item rows (blank rows left for additions)


class Ctx:
    """Address helpers shared by every builder."""

    def __init__(self, wb, reg):
        self.wb = wb
        self.reg = reg

    def a(self, key):
        return f"'{ASSUMP}'!$F${self.reg.row(ASSUMP, key)}"

    def fy(self, key, fy_expr):
        r = self.reg.row(BYFY, key)
        return f"INDEX('{BYFY}'!$C${r}:$H${r},1+{fy_expr})"

    def ot(self, col):
        return f"'{ONETIME}'!${col}${OT_FIRST}:${col}${OT_LAST}"


def build_assumptions(ws, reg):
    ws.column_dimensions["A"].width = 58
    ws.column_dimensions["B"].width = 9
    for c in "CDEF":
        ws.column_dimensions[c].width = 14
    ws.column_dimensions["G"].width = 70
    ws["A1"] = "前提条件（青字=入力値／黒字=計算／黄色=重要前提）"
    ws["A1"].font = font(bold=True, size=12)
    ws["A2"] = "シナリオ連動の項目は C〜E に悲観・標準・楽観、価格はC〜EにA・B・C案を入力。F列が採用値（他シートはF列のみ参照）。"
    ws["A2"].font = font(size=9, italic=True)
    headers = ["項目", "単位", "値1\n悲観 / A案", "値2\n標準 / B案", "値3\n楽観 / C案", "採用値", "出典・根拠"]
    for i, h in enumerate(headers, start=1):
        style_header_cell(ws.cell(row=4, column=i, value=h))
    ws.row_dimensions[4].height = 30
    ws.freeze_panes = "C5"

    r = 5
    selectors = {}
    for p in A.PARAMS:
        if isinstance(p, tuple):
            cell = ws.cell(row=r, column=1, value=p[1])
            cell.font = font(bold=True)
            for c in range(1, 8):
                ws.cell(row=r, column=c).fill = SECTION_FILL
            r += 1
            continue
        reg.rows[(ASSUMP, p["key"])] = r
        fmt = FMT[p.get("fmt", "yen")]
        ws.cell(row=r, column=1, value=p["label"]).font = font()
        ws.cell(row=r, column=2, value=p["unit"]).font = font(color="595959", size=9)
        sel = p.get("sel")
        if sel:
            for j, v in enumerate(p["values"]):
                c = ws.cell(row=r, column=3 + j, value=v)
                c.font = font(color=BLUE)
                c.number_format = fmt
            sel_row = selectors["scenario" if sel == "scenario" else "price_case"]
            f = ws.cell(row=r, column=6, value=f"=INDEX(C{r}:E{r},$F${sel_row})")
            f.font = font()
        else:
            f = ws.cell(row=r, column=6, value=p["value"])
            f.font = font(color=BLUE)
        f.number_format = fmt
        if p.get("key_cell"):
            f.fill = YELLOW_FILL
        src = ws.cell(row=r, column=7, value=p["src"])
        src.font = font(size=9, color="C00000" if "【仮】" in p["src"] else "595959")
        if p["key"] in ("scenario", "price_case"):
            selectors[p["key"]] = r
        r += 1
        if p["key"] == "mix_ume":
            ws.cell(row=r, column=1, value="構成比 合計（100%であること）").font = font(bold=True)
            chk = ws.cell(row=r, column=6, value=f"=SUM(F{r-3}:F{r-1})")
            chk.number_format = FMT["pct"]
            chk.font = font(bold=True)
            ws.cell(row=r, column=7, value='=IF(ROUND(F{0},4)=1,"OK","要修正：合計が100%ではありません")'.format(r)).font = font(size=9)
            r += 1
    return r


def register_by_fy(reg):
    r = 6
    for p in A.BY_FY:
        if isinstance(p, tuple):
            r += 1
            continue
        reg.rows[(BYFY, p["key"])] = r
        r += 1


def build_by_fy(ws, reg):
    ws.column_dimensions["A"].width = 46
    ws.column_dimensions["B"].width = 9
    for c in "CDEFGH":
        ws.column_dimensions[c].width = 13
    ws.column_dimensions["I"].width = 70
    ws["A1"] = "年度別前提（月額は各年度の毎月に適用。準備期は『固定費発生開始月』以降のみ計上）"
    ws["A1"].font = font(bold=True, size=12)
    ws.cell(row=4, column=1, value="年度インデックス").font = font(size=9)
    style_header_cell(ws.cell(row=5, column=1, value="項目"))
    style_header_cell(ws.cell(row=5, column=2, value="単位"))
    for j in range(N_FY):
        ws.cell(row=4, column=3 + j, value=j).font = font(size=9)
        style_header_cell(ws.cell(row=5, column=3 + j, value=FY_LABELS[j]))
    style_header_cell(ws.cell(row=5, column=9, value="出典・根拠"))
    ws.row_dimensions[5].height = 30
    ws.freeze_panes = "C6"
    rev_row = reg.row(ANNUAL, "revenue")
    r = 6
    for p in A.BY_FY:
        if isinstance(p, tuple):
            cell = ws.cell(row=r, column=1, value=p[1])
            cell.font = font(bold=True)
            for c in range(1, 10):
                ws.cell(row=r, column=c).fill = SECTION_FILL
            r += 1
            continue
        ws.cell(row=r, column=1, value=p["label"]).font = font()
        ws.cell(row=r, column=2, value=p["unit"]).font = font(color="595959", size=9)
        fmt = FMT[p.get("fmt", "yen")]
        for j, v in enumerate(p["values"]):
            if v == "auto":
                src_col = "CDEFGH"[j - 2]
                v = f"=IF('{ANNUAL}'!{src_col}{rev_row}>10000000,1,0)"
                c = ws.cell(row=r, column=3 + j, value=v)
                c.font = font()
            else:
                c = ws.cell(row=r, column=3 + j, value=v)
                c.font = font(color=BLUE)
            c.number_format = fmt
        ws.cell(row=r, column=9, value=p["src"]).font = font(
            size=9, color="C00000" if "【仮】" in p["src"] else "595959")
        r += 1


def build_one_time(ws):
    widths = {"A": 46, "B": 11, "C": 13, "D": 11, "E": 12, "F": 60}
    for k, v in widths.items():
        ws.column_dimensions[k].width = v
    ws["A1"] = "初期投資・一時項目（行を追加する場合は 40 行目までの空欄に入力）"
    ws["A1"].font = font(bold=True, size=12)
    ws["A2"] = "区分: 費用=発生月に費用計上 / 繰延資産=60ヶ月均等償却（IBJ加盟金等） / 補助金収入=営業外収益として入金月に計上"
    ws["A2"].font = font(size=9, italic=True)
    for i, h in enumerate(["項目", "年月", "金額（税込）", "区分", "償却終了月", "出典・根拠"], start=1):
        style_header_cell(ws.cell(row=4, column=i, value=h))
    r = OT_FIRST
    for name, d, amount, kind, src in A.ONE_TIME:
        ws.cell(row=r, column=1, value=name).font = font()
        c = ws.cell(row=r, column=2, value=d)
        c.font = font(color=BLUE)
        c.number_format = FMT["date"]
        c = ws.cell(row=r, column=3, value=amount)
        c.font = font(color=BLUE)
        c.number_format = FMT["yen"]
        ws.cell(row=r, column=4, value=kind).font = font(color=BLUE)
        ws.cell(row=r, column=6, value=src).font = font(
            size=9, color="C00000" if "【仮】" in src else "595959")
        r += 1
    for r in range(OT_FIRST, OT_LAST + 1):
        e = ws.cell(row=r, column=5,
                    value=f'=IF(B{r}="","",EDATE(DATE(YEAR(B{r}),MONTH(B{r}),1),60))')
        e.number_format = FMT["date"]
        e.font = font()
    tot = OT_LAST + 2
    ws.cell(row=tot, column=1, value="合計").font = font(bold=True)
    c = ws.cell(row=tot, column=3, value=f"=SUM(C{OT_FIRST}:C{OT_LAST})")
    c.number_format = FMT["yen"]
    c.font = font(bold=True)
    ws.cell(row=tot, column=1).comment = Comment("区分別の内訳は月次PL／月次CFに反映されます", "Orbits model")
    ws.cell(row=tot, column=1).alignment = Alignment(horizontal="left")
