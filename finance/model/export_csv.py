"""Export the recalculated model to CSV files for spreadsheet import (values only).

Usage: python3 export_csv.py   (after build_model.py + sensitivity.py so the workbook has cached values)
Writes finance/exports/*.csv as UTF-8 with BOM (opens cleanly in Google Sheets and Excel).
"""
import csv
from datetime import date, datetime
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[2]
MODEL = ROOT / "finance" / "orbits_financial_model.xlsx"
OUT = ROOT / "finance" / "exports"

SHEETS = [
    ("年次計画", "01_5ヵ年計画_PL_CF_BS.csv"),
    ("経営指標", "02_経営指標.csv"),
    ("損益分岐", "03_損益分岐.csv"),
    ("月次PL", "04_月次損益計画.csv"),
    ("月次CF", "05_月次資金繰り表_CF計算書.csv"),
    ("月次試算表", "06_月次試算表_BS_累計PL.csv"),
    ("会員推移", "07_会員推移.csv"),
    ("借入返済表", "08_借入返済表.csv"),
    ("ユニットエコノミクス", "09_ユニットエコノミクス.csv"),
    ("感度分析", "10_感度分析.csv"),
    ("前提条件", "11_前提条件.csv"),
]


def _fmt(v):
    if v is None:
        return ""
    if isinstance(v, (datetime, date)):
        return v.strftime("%Y-%m")
    if isinstance(v, str):
        return v.replace("\n", " ")
    if isinstance(v, float):
        return round(v, 2) if abs(v) < 100 else round(v)
    return v


def export():
    OUT.mkdir(parents=True, exist_ok=True)
    wb = load_workbook(MODEL, data_only=True)
    written = []
    for sheet, name in SHEETS:
        ws = wb[sheet]
        rows = []
        for r in ws.iter_rows(values_only=True):
            vals = [_fmt(v) for v in r]
            while vals and vals[-1] == "":
                vals.pop()
            rows.append(vals)
        while rows and not rows[-1]:
            rows.pop()
        path = OUT / name
        with path.open("w", newline="", encoding="utf-8-sig") as f:
            csv.writer(f).writerows(rows)
        written.append(path)
    return written


if __name__ == "__main__":
    for p in export():
        print(p)
    import export_site  # site/data/model.json for the representative's website
    print(export_site.export())
