// Read a repository markdown document and render it to HTML for the site, with
// the novice notes inserted before matching chapters and links rewritten to site pages.
import fs from "node:fs";
import path from "node:path";
import { Marked } from "marked";
import { routeForFile } from "./docs.mjs";

const ROOT = path.resolve(process.cwd(), "..");

const escapeHtml = (s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");

function noteFor(notes, headingText) {
  if (!notes) return null;
  const m = headingText.match(/^([0-9]+|[A-Z])[.．]/);
  return m ? notes[m[1]] ?? null : null;
}

// Insert a note block (raw HTML, separated by blank lines so markdown treats it as a block) before chapters.
function withNotes(md, notes) {
  const out = [];
  let inFence = false;
  for (const line of md.split("\n")) {
    if (line.startsWith("```")) inFence = !inFence;
    const h = !inFence && line.match(/^(#{1,2})\s+(.*)$/);
    if (h) {
      const note = noteFor(notes, h[2].trim());
      if (note) {
        const body = new Marked().parseInline(note);
        out.push("", `<div class="chapter-note"><p class="chapter-note__label">この章でわかること</p><p>${body}</p></div>`, "");
      }
    }
    out.push(line);
  }
  return out.join("\n");
}

function linkTarget(href) {
  if (/^https?:\/\//.test(href)) return { href, external: true };
  if (href.startsWith("#")) return { href, external: false };
  const route = routeForFile(href);
  if (route) return { href: route, external: false };
  const base = href.split("/").pop();
  if (/\.(xlsx|docx|csv)$/.test(base)) return { href: `/files/${encodeURIComponent(base)}`, external: false };
  return null; // repository-internal path with no page: render as plain text
}

export function renderMarkdownFile(file, { notes, dropTitle = true } = {}) {
  let md = fs.readFileSync(path.join(ROOT, file), "utf8");
  if (dropTitle) md = md.replace(/^# .*\n/, "");
  md = withNotes(md, notes);

  const toc = [];
  let n = 0;
  const marked = new Marked({ gfm: true });
  marked.use({
    renderer: {
      heading({ tokens, depth }) {
        const text = this.parser.parseInline(tokens);
        const id = `s${(n += 1)}`;
        if (depth <= 2) toc.push({ id, depth, text: text.replace(/<[^>]+>/g, "") });
        return `<h${depth + 1} id="${id}">${text}</h${depth + 1}>\n`;
      },
      link({ href, tokens }) {
        const text = this.parser.parseInline(tokens);
        const t = linkTarget(href);
        if (!t) return `<span class="repo-path">${text}</span>`;
        const ext = t.external ? ' target="_blank" rel="noopener noreferrer"' : "";
        return `<a href="${escapeHtml(t.href)}"${ext}>${text}</a>`;
      },
      html({ text }) {
        return text;
      },
    },
  });
  let html = marked.parse(md);
  html = html.replace(/<table>/g, '<div class="table-wrap"><table>').replace(/<\/table>/g, "</table></div>");
  return { html, toc };
}
