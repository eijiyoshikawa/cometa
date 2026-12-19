// Convert the Slides deck (project/ HTML + deck.css) into an editable .pptx:
// each slide is laid out in Chromium, then every painted box, text block, table,
// icon and arrow is re-created as a native PowerPoint object at the same place.
// Speaker notes, slide numbers and the in-deck links (質問一覧 ⇄ 各ページ) are kept.
//
// Usage: node deck_to_pptx.js <folder that holds project/> <out.pptx>
// Needs playwright, pptxgenjs, react, react-dom, react-icons and sharp on NODE_PATH.
// Set PPTX_SKILL to the pptx skill folder to also write the deck's colors and fonts into the theme.
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');
const pptxgen = require('pptxgenjs');
const React = require('react');
const RDS = require('react-dom/server');
const Fi = require('react-icons/fi');
const sharp = require('sharp');
const applyTheme = process.env.PPTX_SKILL ? require(process.env.PPTX_SKILL + '/scripts/apply_theme.js').applyTheme : null;

const [ROOT, OUT] = process.argv.slice(2);
const PX = 13.3333 / 1920; // inches per CSS px (LAYOUT_WIDE)
const PT = 0.5; // points per CSS px
const SERIF = 'Shippori Mincho';
const SANS = 'Zen Kaku Gothic New';
const ICONS = { Check: Fi.FiCheck, Book: Fi.FiBookOpen, Clock: Fi.FiClock, Verified: Fi.FiCheckCircle, Lock: Fi.FiLock, Trust: Fi.FiShield };
const THEME = {
  name: 'Orbits', headFontFace: SERIF, bodyFontFace: SANS,
  colors: { dk1: '2A2733', lt1: 'FFFDFB', dk2: '2F3A5F', lt2: 'FBF7F2', accent1: 'A23F5A', accent2: '2F3A5F',
    accent3: '2F6383', accent4: 'F3DFE4', accent5: '8C8087', accent6: '57525F', hlink: 'A23F5A', folHlink: 'A23F5A' },
};

const deck = JSON.parse(fs.readFileSync(path.join(ROOT, 'project/deck.json'), 'utf8'));
const css = fs.readFileSync(path.join(ROOT, 'project/deck.css'), 'utf8');
const links = Object.values(deck.faces).map((f) => `<link rel="stylesheet" href="${f.href}">`).join('');
const sectionStarts = Object.fromEntries(Object.values(deck.sections).map((s) => [s.start, s.description.split('：')[0]]));

// Runs in the page: list the boxes, texts, tables, icons and shapes of the slide in paint order.
function extract() {
  const sec = document.querySelector('section');
  const sr = sec.getBoundingClientRect();
  const TEXT = new Set(['P', 'H1', 'H2', 'H3']);
  const hex = (c) => {
    const m = c.match(/rgba?\(([\d.]+),\s*([\d.]+),\s*([\d.]+)(?:,\s*([\d.]+))?/);
    if (!m) return null;
    return { hex: [m[1], m[2], m[3]].map((v) => (+v).toString(16).padStart(2, '0')).join('').toUpperCase(), a: m[4] === undefined ? 1 : +m[4] };
  };
  const box = (el) => { const r = el.getBoundingClientRect(); return { x: r.left - sr.left, y: r.top - sr.top, w: r.width, h: r.height }; };
  const num = (v) => parseFloat(v) || 0;
  const style = (el) => {
    const cs = getComputedStyle(el);
    return {
      size: num(cs.fontSize), bold: +cs.fontWeight >= 600, color: hex(cs.color).hex,
      serif: /Shippori/.test(cs.fontFamily), align: cs.textAlign, lineHeight: num(cs.lineHeight) || num(cs.fontSize) * 1.2,
      letter: num(cs.letterSpacing),
    };
  };
  const runsOf = (el) => {
    const out = [];
    const rec = (node, st) => {
      if (node.nodeType === 3) { const t = node.textContent.replace(/[ \t\r\n]+/g, ' '); if (t) out.push({ text: t, ...st }); return; }
      if (node.nodeType !== 1) return;
      if (node.tagName === 'BR') { out.push({ br: true }); return; }
      if (node.tagName === 'X-ICON' || node.tagName === 'ASIDE') return;
      const cs = getComputedStyle(node);
      const s = { ...st, color: hex(cs.color).hex, bold: +cs.fontWeight >= 600, underline: cs.textDecorationLine.includes('underline') };
      if (node.tagName === 'A') { const m = (node.getAttribute('href') || '').match(/#slide-(\d+)/); if (m) s.slide = +m[1]; }
      node.childNodes.forEach((c) => rec(c, s));
    };
    const cs = getComputedStyle(el);
    el.childNodes.forEach((c) => rec(c, { color: hex(cs.color).hex, bold: +cs.fontWeight >= 600, underline: false }));
    while (out.length && !out[0].br && !out[0].text.trim()) out.shift();
    if (out.length && out[0].text) out[0].text = out[0].text.replace(/^ /, '');
    const last = out[out.length - 1];
    if (last && last.text) last.text = last.text.replace(/ $/, '');
    return out;
  };
  const paint = (el) => {
    const cs = getComputedStyle(el);
    const bg = hex(cs.backgroundColor);
    const side = (s) => ({ w: num(cs[`border${s}Width`]), c: hex(cs[`border${s}Color`]).hex });
    const borders = { t: side('Top'), r: side('Right'), b: side('Bottom'), l: side('Left') };
    const radii = ['TopLeft', 'TopRight', 'BottomRight', 'BottomLeft'].map((k) => num(cs[`border${k}Radius`]));
    const parent = el.parentElement;
    const pcs = parent ? getComputedStyle(parent) : null;
    const clipTop = pcs && pcs.overflow === 'hidden' && num(pcs.borderTopLeftRadius) > 0
      && Math.abs(el.getBoundingClientRect().top - parent.getBoundingClientRect().top - num(pcs.borderTopWidth)) < 3
      ? num(pcs.borderTopLeftRadius) : 0;
    const pad = ['Left', 'Right', 'Bottom', 'Top'].map((k) => num(cs[`padding${k}`]));
    return { fill: bg && bg.a > 0 ? bg.hex : null, borders, radii, clipTop, pad };
  };
  const items = [];
  const walk = (el) => {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || el.tagName === 'ASIDE') return;
    const tag = el.tagName.toUpperCase();
    if (tag === 'SVG') { el.setAttribute('data-cap', String(items.length)); items.push({ type: 'svg', ...box(el), cap: items.length }); return; }
    if (tag === 'IMG') {
      const op = cs.objectPosition.split(' ').map((v) => (v.endsWith('%') ? parseFloat(v) / 100 : 0.5));
      items.push({ type: 'img', src: el.getAttribute('src'), alt: el.getAttribute('alt') || '', ...box(el), pos: op,
        radii: ['TopLeft', 'TopRight', 'BottomRight', 'BottomLeft'].map((k) => num(cs[`border${k}Radius`])) });
      return;
    }
    if (tag === 'X-ICON') { items.push({ type: 'icon', name: el.getAttribute('name'), color: hex(cs.color).hex, ...box(el) }); return; }
    if (tag === 'X-SHAPE') { items.push({ type: 'arrow', fill: hex(cs.backgroundColor).hex, ...box(el) }); return; }
    if (tag === 'TABLE') {
      const rows = [...el.rows].map((tr) => ({
        fill: (() => { const b = hex(getComputedStyle(tr).backgroundColor); return b && b.a > 0 ? b.hex : null; })(),
        h: tr.getBoundingClientRect().height,
        cells: [...tr.cells].map((td) => ({ runs: runsOf(td), w: td.getBoundingClientRect().width, explicit: td.style.textAlign || '', ...style(td) })),
      }));
      items.push({ type: 'table', ...box(el), rows, size: num(cs.fontSize) });
      return;
    }
    const p = paint(el);
    const hasBorder = Object.values(p.borders).some((b) => b.w > 0);
    const isText = TEXT.has(tag) || tag === 'UL';
    if (el !== document.querySelector('section') && (p.fill || hasBorder)) {
      items.push({ type: 'box', ...box(el), ...p, text: isText ? (tag === 'UL' ? null : { runs: runsOf(el), ...style(el) }) : null });
      if (isText && tag !== 'UL') return;
    }
    if (tag === 'UL') {
      const lis = [...el.children].map((li) => runsOf(li));
      items.push({ type: 'list', ...box(el), lis, pad: num(cs.paddingLeft), ...style(el) });
      return;
    }
    if (TEXT.has(tag)) { items.push({ type: 'text', ...box(el), runs: runsOf(el), ...style(el), pad: paint(el).pad }); return; }
    [...el.children].forEach(walk);
  };
  [...sec.children].forEach(walk);
  const after = getComputedStyle(sec, '::after').content;
  return { bg: hex(getComputedStyle(sec).backgroundColor).hex, items, pageNo: after && after !== 'none' };
}

async function iconPng(name, color) {
  const Icon = ICONS[name] || Fi.FiCircle;
  const svg = RDS.renderToStaticMarkup(React.createElement(Icon, { size: 256, color: `#${color}` }));
  const buf = await sharp(Buffer.from(svg)).png().toBuffer();
  return 'image/png;base64,' + buf.toString('base64');
}

// Photos: the slides point at the artifact's asset store (/_blob/<id>); photos/blobs.json maps each id to the file kept here.
// PowerPoint cannot show WebP, so each photo is cropped like object-fit: cover (with object-position), rounded like the slide
// (the corners are filled with the slide's background color) and saved as JPEG.
const BLOBS = (() => { try { return JSON.parse(fs.readFileSync(path.join(ROOT, 'photos/blobs.json'), 'utf8')); } catch { return {}; } })();
async function photoData(it, bg) {
  const id = (it.src.match(/\/_blob\/([0-9a-f]+)/) || [])[1];
  if (!id || !BLOBS[id]) throw new Error(`photo not found for ${it.src} (add it to photos/blobs.json)`);
  const file = path.join(ROOT, 'photos', BLOBS[id]);
  const meta = await sharp(file).metadata();
  const scale = Math.max(it.w / meta.width, it.h / meta.height);
  const cw = Math.min(meta.width, Math.round(it.w / scale)), ch = Math.min(meta.height, Math.round(it.h / scale));
  const left = Math.round((meta.width - cw) * it.pos[0]), top = Math.round((meta.height - ch) * it.pos[1]);
  const W = Math.round(it.w * 1.5), H = Math.round(it.h * 1.5);
  let img = sharp(file).extract({ left, top, width: cw, height: ch }).resize(W, H);
  const jpeg = async (s) => 'image/jpeg;base64,' + (await s.jpeg({ quality: 85 }).toBuffer()).toString('base64');
  if (!it.radii.some((r) => r > 0)) return jpeg(img);
  const [a, b, c, d] = it.radii.map((r) => Math.min(r * 1.5, W / 2, H / 2));
  const mask = `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}"><path d="M${a},0 H${W - b} Q${W},0 ${W},${b} V${H - c} Q${W},${H} ${W - c},${H} H${d} Q0,${H} 0,${H - d} V${a} Q0,0 ${a},0 Z" fill="#fff"/></svg>`;
  const cut = await sharp(await img.png().toBuffer()).composite([{ input: Buffer.from(mask), blend: 'dest-in' }]).png().toBuffer();
  return jpeg(sharp(cut).flatten({ background: '#' + bg }));
}

const inch = (px) => +(px * PX).toFixed(4);
const pos = (it) => ({ x: inch(it.x), y: inch(it.y), w: inch(it.w), h: inch(it.h) });

function textRuns(runs, base, extra = {}) {
  const out = [];
  runs.forEach((r, i) => {
    if (r.br) { if (out.length) out[out.length - 1].options.breakLine = true; return; }
    const o = { color: r.color, bold: r.bold, fontFace: base.serif ? SERIF : SANS, fontSize: +(base.size * PT).toFixed(1), ...extra };
    if (r.underline) o.underline = { style: 'sng' };
    if (r.slide) o.hyperlink = { slide: r.slide, tooltip: `${r.slide}ページへ` };
    out.push({ text: r.text, options: o });
  });
  return out;
}

const alignOf = (a) => (a === 'center' ? 'center' : a === 'right' || a === 'end' ? 'right' : 'left');

function addText(slide, it, runs, opts = {}) {
  if (!runs.length) return;
  // a little extra width so PowerPoint / Google Slides do not wrap a line earlier than the browser did
  const slack = Math.max(16, it.w * 0.05, it.size * 0.5);
  let { x, w } = it;
  const al = alignOf(it.align);
  if (al === 'left') w += slack; else if (al === 'right') { x -= slack; w += slack; } else { x -= slack / 2; w += slack; }
  slide.addText(textRuns(runs, it), {
    x: inch(x), y: inch(it.y), w: inch(w), h: inch(it.h), margin: 0, valign: 'top', align: al, isTextBox: true,
    lineSpacing: +(it.lineHeight * PT).toFixed(1), charSpacing: it.letter ? +(it.letter * PT).toFixed(1) : undefined,
    fit: 'none', wrap: true, ...opts,
  });
}

function addBox(slide, pres, it) {
  const [tl, tr, br, bl] = it.radii;
  const uniform = tl === tr && tr === br && br === bl;
  const allBorders = ['t', 'r', 'b', 'l'].map((k) => it.borders[k]);
  const fullBorder = allBorders.every((b) => b.w > 0 && b.w === allBorders[0].w && b.c === allBorders[0].c);
  const line = fullBorder ? { color: allBorders[0].c, width: +(allBorders[0].w * PT).toFixed(2) } : { type: 'none' };
  const minSide = Math.min(it.w, it.h);
  let shape = pres.ShapeType.rect;
  const opt = { ...pos(it), line };
  if (it.fill) opt.fill = { color: it.fill }; else opt.fill = { type: 'none' };
  if (uniform && tl > 0) {
    if (tl >= minSide / 2 - 1) shape = pres.ShapeType.ellipse;
    else { shape = pres.ShapeType.roundRect; opt.rectRadius = inch(tl); }
  }
  if (it.text) {
    const runs = textRuns(it.text.runs, it.text);
    const [l, r, b, t] = it.pad.map((v) => +(v * PT).toFixed(1));
    const centered = shape === pres.ShapeType.ellipse || it.text.align === 'center';
    // small pills: give the label room so it does not wrap inside the pill
    if (shape !== pres.ShapeType.ellipse && it.w < 600) opt.w = inch(it.w + Math.max(16, it.w * 0.06, it.text.size * 0.5));
    slide.addText(runs, { ...opt, shape, margin: [l, r, b, t], valign: centered ? 'middle' : 'top', align: alignOf(it.text.align),
      lineSpacing: +(it.text.lineHeight * PT).toFixed(1), fit: 'none' });
  } else {
    slide.addShape(shape, opt);
  }
  // a parent with rounded corners and overflow:hidden clips this box's top corners: round them, square the bottom
  if (it.clipTop && it.fill && !it.text) {
    slide.addShape(pres.ShapeType.roundRect, { ...pos(it), rectRadius: inch(it.clipTop), fill: { color: it.fill }, line: { type: 'none' } });
    slide.addShape(pres.ShapeType.rect, { x: inch(it.x), y: inch(it.y + it.clipTop), w: inch(it.w), h: inch(it.h - it.clipTop), fill: { color: it.fill }, line: { type: 'none' } });
  }
  if (!fullBorder) {
    const B = it.borders;
    const bar = (x, y, w, h, c) => slide.addShape(pres.ShapeType.rect, { x: inch(x), y: inch(y), w: inch(w), h: inch(h), fill: { color: c }, line: { type: 'none' } });
    if (B.l.w) bar(it.x, it.y, B.l.w, it.h, B.l.c);
    if (B.t.w) bar(it.x, it.y, it.w, B.t.w, B.t.c);
    if (B.b.w) bar(it.x, it.y + it.h - B.b.w, it.w, B.b.w, B.b.c);
    if (B.r.w) bar(it.x + it.w - B.r.w, it.y, B.r.w, it.h, B.r.c);
  }
}

function addTable(slide, it) {
  const colAlign = it.rows[0].cells.map((c) => c.explicit || 'left');
  const rows = it.rows.map((row, ri) => row.cells.map((c, ci) => ({
    text: textRuns(c.runs, c, {}),
    options: {
      fill: row.fill ? { color: row.fill } : undefined, color: c.color, bold: c.bold, align: alignOf(colAlign[ci]), valign: 'middle',
      fontFace: c.serif ? SERIF : SANS, fontSize: +(c.size * PT).toFixed(1),
      border: ri === 0 ? [{ type: 'none' }, { type: 'none' }, { type: 'none' }, { type: 'none' }]
        : [{ type: 'none' }, { type: 'none' }, { pt: 0.75, color: 'E4D7D2' }, { type: 'none' }],
      margin: [6, 10, 6, 10],
    },
  })));
  slide.addTable(rows, {
    x: inch(it.x), y: inch(it.y), w: inch(it.w),
    colW: it.rows[0].cells.map((c) => inch(c.w)), rowH: it.rows.map((r) => inch(r.h)),
    autoPage: false,
  });
}

(async () => {
  const pres = new pptxgen();
  pres.layout = 'LAYOUT_WIDE';
  pres.title = deck.title;
  pres.author = '株式会社Cometa';
  pres.company = '株式会社Cometa';
  pres.theme = { headFontFace: SERIF, bodyFontFace: SANS };
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 2 });
  const report = [];
  let section = null;
  for (const [i, id] of deck.order.entries()) {
    const src = fs.readFileSync(path.join(ROOT, 'project/slides', `${id}.html`), 'utf8');
    const notes = (src.match(/<aside>([\s\S]*?)<\/aside>/) || [, ''])[1].trim();
    const html = `<!doctype html><html><head><meta charset="utf-8">${links}<style>${css}
      html,body{margin:0} body{counter-reset: page ${i}} section{width:1920px;height:1080px;position:relative;overflow:hidden}
      *{animation:none !important}</style></head><body>${src.replace(/<aside>[\s\S]*?<\/aside>/, '')}</body></html>`;
    await page.setContent(html, { waitUntil: 'networkidle' });
    await page.evaluate(() => document.fonts.ready);
    const data = await page.evaluate(extract);
    if (sectionStarts[id]) { section = sectionStarts[id]; pres.addSection({ title: section }); }
    const slide = pres.addSlide({ sectionTitle: section });
    slide.background = { color: data.bg };
    for (const it of data.items) {
      if (it.type === 'box') addBox(slide, pres, it);
      else if (it.type === 'text') addText(slide, it, it.runs);
      else if (it.type === 'list') {
        const runs = [];
        it.lis.forEach((li, k) => {
          const tr = textRuns(li, it, { bullet: { indent: +(it.pad * PT).toFixed(1) } });
          if (k < it.lis.length - 1 && tr.length) tr[tr.length - 1].options.breakLine = true;
          runs.push(...tr);
        });
        slide.addText(runs, { ...pos(it), w: inch(it.w + Math.max(16, it.w * 0.05)), margin: 0, valign: 'top', isTextBox: true,
          lineSpacing: +(it.lineHeight * PT).toFixed(1), fit: 'none' });
      } else if (it.type === 'table') addTable(slide, it);
      else if (it.type === 'img') slide.addImage({ data: await photoData(it, data.bg), ...pos(it), altText: it.alt });
      else if (it.type === 'icon') slide.addImage({ data: await iconPng(it.name, it.color), ...pos(it), altText: it.name });
      else if (it.type === 'arrow') slide.addShape(pres.ShapeType.rightArrow, { ...pos(it), fill: { color: it.fill }, line: { type: 'none' } });
      else if (it.type === 'svg') {
        await page.evaluate(() => { document.querySelector('section').style.background = 'transparent'; });
        const buf = await page.locator(`[data-cap="${it.cap}"]`).screenshot({ omitBackground: true });
        await page.evaluate((bg) => { document.querySelector('section').style.background = '#' + bg; }, data.bg);
        slide.addImage({ data: 'image/png;base64,' + buf.toString('base64'), ...pos(it), altText: 'Orbits（軌道）をイメージした線画' });
      }
    }
    if (data.pageNo) {
      slide.slideNumber = { x: inch(1920 - 128 - 80), y: inch(1080 - 64 - 31), w: inch(80), h: inch(31), fontFace: SANS, fontSize: 12, color: '57525F', align: 'right' };
    }
    if (notes) slide.addNotes(notes);
    report.push(`${i + 1} ${id}: ${data.items.length} items`);
  }
  await browser.close();
  await pres.writeFile({ fileName: OUT });
  if (applyTheme) await applyTheme(OUT, THEME);
  console.log(report.join('\n'));
})();
