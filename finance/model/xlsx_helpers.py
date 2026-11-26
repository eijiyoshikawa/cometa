"""Shared styles and grid builders for the Orbits financial model.

Rows are registered first (key -> row number) and formulas are rendered later,
so a line may reference rows that are defined further down or on other sheets.
"""
from datetime import date

from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as col_letter

FONT_NAME = "Arial"
BLUE = "0000FF"
GREEN = "008000"
BLACK = "000000"
YELLOW_FILL = PatternFill("solid", fgColor="FFFF00")
HEADER_FILL = PatternFill("solid", fgColor="1F3864")
SECTION_FILL = PatternFill("solid", fgColor="D9E1F2")
TOTAL_FILL = PatternFill("solid", fgColor="F2F2F2")
THIN = Side(style="thin", color="BFBFBF")

FMT = {
    "yen": '#,##0;(#,##0);"-"',
    "num1": '#,##0.0;(#,##0.0);"-"',
    "num2": '#,##0.00;(#,##0.00);"-"',
    "int": '#,##0;(#,##0);"-"',
    "pct": '0.0%;(0.0%);"-"',
    "date": "yyyy/mm",
    "fulldate": "yyyy/mm/dd",
    "text": "@",
    "mult": '0.00"x";(0.00"x");"-"',
    "years": '0.0"年";(0.0"年");"-"',
    "months": '0.0"ヶ月";(0.0"ヶ月");"-"',
}

START = date(2026, 11, 1)
N_MONTHS = 72  # 2026-11 .. 2032-10
OPEN_INDEX = 3  # 2027-02 本格オープン（2026-12-16 リリース＝HP・SNS公開と事前相談のみ）
FY_LABELS = [
    "1年目\n第6期 26/11-27/10",
    "2年目\n第7期 27/11-28/10",
    "3年目\n第8期 28/11-29/10",
    "4年目\n第9期 29/11-30/10",
    "5年目\n第10期 30/11-31/10",
    "6年目\n第11期 31/11-32/10",
]
N_FY = len(FY_LABELS)


def month_date(i):
    y, m = divmod(START.month - 1 + i, 12)
    return date(START.year + y, m + 1, 1)


def font(color=BLACK, bold=False, size=10, italic=False):
    return Font(name=FONT_NAME, color=color, bold=bold, size=size, italic=italic)


def style_header_cell(cell):
    cell.font = Font(name=FONT_NAME, color="FFFFFF", bold=True, size=10)
    cell.fill = HEADER_FILL
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def is_cross_sheet(formula):
    return isinstance(formula, str) and formula.startswith("=") and "!" in formula


class Registry:
    """Global (sheet, key) -> row map shared by every builder."""

    def __init__(self):
        self.rows = {}
        self.cells = {}  # (sheet, key) -> absolute address for single cells

    def row(self, sheet, key):
        try:
            return self.rows[(sheet, key)]
        except KeyError as exc:
            raise KeyError(f"unknown row {sheet}:{key}") from exc

    def cell(self, sheet, key):
        try:
            return self.cells[(sheet, key)]
        except KeyError as exc:
            raise KeyError(f"unknown cell {sheet}:{key}") from exc


def qs(sheet):
    return f"'{sheet}'"


class TimeSheet:
    """A sheet whose data columns are periods (months or fiscal years)."""

    def __init__(self, wb, reg, title, n_periods, first_col, header_rows, label_width=34):
        self.ws = wb.create_sheet(title)
        self.reg = reg
        self.title = title
        self.n = n_periods
        self.fc = first_col
        self.next_row = header_rows + 1
        self.specs = []
        self.ws.column_dimensions["A"].width = label_width
        self.ws.column_dimensions["B"].width = 9
        for c in range(first_col, first_col + n_periods):
            self.ws.column_dimensions[col_letter(c)].width = 11.5
        self.ws.freeze_panes = self.ws.cell(row=header_rows + 1, column=first_col)

    # ---- address helpers -------------------------------------------------
    def col(self, i):
        return col_letter(self.fc + i)

    def first_last(self):
        return col_letter(self.fc), col_letter(self.fc + self.n - 1)

    def ref(self, key, i, sheet=None):
        sheet = sheet or self.title
        r = self.reg.row(sheet, key)
        a = f"{col_letter(self.fc + i)}{r}"
        return a if sheet == self.title else f"{qs(sheet)}!{a}"

    def row_range(self, key, sheet=None, absolute=True):
        sheet = sheet or self.title
        r = self.reg.row(sheet, key)
        f, l = self.first_last()
        rng = f"${f}${r}:${l}${r}" if absolute else f"{f}{r}:{l}{r}"
        return rng if sheet == self.title else f"{qs(sheet)}!{rng}"

    # ---- row registration ------------------------------------------------
    def section(self, label):
        self.specs.append(("section", self.next_row, label))
        self.next_row += 1

    def blank(self):
        self.next_row += 1

    def line(self, key, label, unit, fn, fmt="yen", total=False, hidden=False, note=None):
        r = self.next_row
        if key:
            self.reg.rows[(self.title, key)] = r
        self.specs.append(("line", r, label, unit, fn, fmt, total, hidden, note))
        self.next_row += 1
        return r

    # ---- rendering -------------------------------------------------------
    def render(self):
        ws = self.ws
        last_col = self.fc + self.n - 1
        for spec in self.specs:
            if spec[0] == "section":
                _, r, label = spec
                cell = ws.cell(row=r, column=1, value=label)
                cell.font = font(bold=True)
                for c in range(1, last_col + 1):
                    ws.cell(row=r, column=c).fill = SECTION_FILL
                continue
            _, r, label, unit, fn, fmt, total, hidden, note = spec
            lc = ws.cell(row=r, column=1, value=label)
            lc.font = font(bold=total)
            if note:
                lc.comment = Comment(note, "Orbits model")
            ws.cell(row=r, column=2, value=unit).font = font(color="595959", size=9)
            for i in range(self.n):
                v = fn(i)
                cell = ws.cell(row=r, column=self.fc + i, value=v)
                color = GREEN if is_cross_sheet(v) and _is_pure_link(v) else BLACK
                if not (isinstance(v, str) and v.startswith("=")):
                    color = BLUE
                cell.font = font(color=color, bold=total)
                cell.number_format = FMT[fmt]
                if total:
                    cell.fill = TOTAL_FILL
                    cell.border = Border(top=THIN)
            if total:
                ws.cell(row=r, column=1).fill = TOTAL_FILL
                ws.cell(row=r, column=2).fill = TOTAL_FILL
            if hidden:
                ws.row_dimensions[r].hidden = True


def _is_pure_link(formula):
    body = formula[1:]
    return "!" in body and not any(op in body for op in "+-*/(),")
