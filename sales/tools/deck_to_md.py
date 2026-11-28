# Build a readable Markdown copy (slide text + speaker notes) of the sales deck.
import json, re, sys, html
from html.parser import HTMLParser

root = sys.argv[1]
deck = json.load(open(f"{root}/project/deck.json", encoding="utf-8"))
BLOCK = {"p", "h1", "h2", "h3", "li", "tr", "div"}

class Text(HTMLParser):
    def __init__(self):
        super().__init__(); self.lines = []; self.cur = []; self.skip = 0; self.cells = None
    def flush(self):
        t = "".join(self.cur).strip()
        if t: self.lines.append(t)
        self.cur = []
    def handle_starttag(self, tag, attrs):
        if tag in ("aside", "svg"): self.skip += 1
        if tag == "br": self.cur.append(" ")
        if tag == "tr": self.flush(); self.cells = []
        if tag in ("td", "th"): self.cur = []
        if tag in BLOCK - {"tr"} and self.cells is None: self.flush()
    def handle_endtag(self, tag):
        if tag in ("aside", "svg"): self.skip -= 1; return
        if tag in ("td", "th") and self.cells is not None:
            self.cells.append("".join(self.cur).strip()); self.cur = []
        elif tag == "tr" and self.cells is not None:
            self.lines.append("| " + " | ".join(self.cells) + " |"); self.cells = None
        elif tag in BLOCK and self.cells is None: self.flush()
    def handle_data(self, d):
        if not self.skip: self.cur.append(d)

out = [f"# {deck['title']}（スライドの文字とトーク台本の控え）", "",
       "> 正本は Slides アーティファクト https://claude.ai/artifact/Vn9iMhLxgRrJmeZeKuwG9j 。",
       "> このファイルは `sales/first_consultation_deck/project/`（スライドの元ファイル）から自動で書き出した控えです。",
       "> 内容を直すときはスライド側を直し、この控えを作り直してください。", ""]
starts = {v["start"]: v["description"] for v in deck["sections"].values()}
todo = []
for n, sid in enumerate(deck["order"], 1):
    src = open(f"{root}/project/slides/{sid}.html", encoding="utf-8").read()
    for line in re.sub(r"<[^>]+>", "\n", src).splitlines():
        line = html.unescape(line).strip(" ・")
        if re.search(r"【(要確定|要確認|予定|作成中|要作成)", line) and "の付いた箇所" not in line and (n, line) not in todo:
            todo.append((n, line))
out += ["## 使う前に決めること・確かめること（スライド内の【要確定】【要確認】【予定】）", "",
        "| ページ | 内容 |", "|---:|---|"]
out += [f"| {n} | {line} |" for n, line in todo]
out.append("")
for n, sid in enumerate(deck["order"], 1):
    if sid in starts: out += [f"## {starts[sid]}", ""]
    src = open(f"{root}/project/slides/{sid}.html", encoding="utf-8").read()
    p = Text(); p.feed(src); p.flush()
    lines = [html.unescape(l) for l in p.lines]
    title = next((l for l in lines if l), sid)
    out.append(f"### {n}. {'表紙' if n == 1 else (lines[1] if len(lines) > 1 else title)}（`{sid}`）")
    out.append("")
    body = lines[2:] if n > 1 else lines
    table = [l for l in body if l.startswith("|")]
    prev_table = False
    for l in body:
        if prev_table and not l.startswith("|"): out.append("")
        prev_table = l.startswith("|")
        if l.startswith("|"):
            if l == table[0]:
                out.append(l); out.append("|" + "---|" * (l.count("|") - 1))
            else:
                out.append(l)
        else:
            out.append(f"- {l}")
    notes = re.search(r"<aside>([\s\S]*?)</aside>", src)
    if notes:
        out += ["", "**トーク台本（スピーカーノート）**", "", "```text", notes.group(1).strip(), "```"]
    out.append("")
open(sys.argv[2], "w", encoding="utf-8").write("\n".join(out))
print("slides:", len(deck["order"]))
