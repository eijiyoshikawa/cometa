// Minimal RFC 4180 CSV reader for the research data files (quoted fields, commas and newlines inside quotes).
import fs from "node:fs";
import path from "node:path";

const ROOT = path.resolve(process.cwd(), "..");

export function parseCsv(text) {
  const rows = [];
  let row = [];
  let field = "";
  let quoted = false;
  for (let i = 0; i < text.length; i += 1) {
    const ch = text[i];
    if (quoted) {
      if (ch === '"' && text[i + 1] === '"') { field += '"'; i += 1; }
      else if (ch === '"') quoted = false;
      else field += ch;
    } else if (ch === '"') quoted = true;
    else if (ch === ",") { row.push(field); field = ""; }
    else if (ch === "\n" || ch === "\r") {
      if (ch === "\r" && text[i + 1] === "\n") i += 1;
      row.push(field); rows.push(row); row = []; field = "";
    } else field += ch;
  }
  if (field !== "" || row.length) { row.push(field); rows.push(row); }
  return rows.filter((r) => r.length > 1 || r[0] !== "");
}

export function readCsv(relPath) {
  const text = fs.readFileSync(path.join(ROOT, relPath), "utf8").replace(/^﻿/, "");
  const [header, ...rows] = parseCsv(text);
  return rows.map((r) => Object.fromEntries(header.map((h, i) => [h, r[i] ?? ""])));
}

export function readText(relPath) {
  return fs.readFileSync(path.join(ROOT, relPath), "utf8");
}
