// Builds PA_REPORT.html and PA_REPORT.pdf from PA_REPORT.md and the SVG diagrams.
// Usage (from this folder): node build_report.js
// Needs pandoc, pdftotext and pdfunite (poppler), and Playwright with Chromium.
// Font: Noto Sans (NotoSans.ttf in ~/.fonts), for the text and the diagrams.
const { execFileSync } = require('child_process');
const fs = require('fs'), os = require('os'), path = require('path');
const { chromium } = require('playwright');

const HERE = __dirname;
const TMP = fs.mkdtempSync(path.join(os.tmpdir(), 'pa-report-'));
const md = fs.readFileSync(path.join(HERE, 'PA_REPORT.md'), 'utf8');
const fm = md.match(/^---\n([\s\S]*?)\n---\n/);
const meta = {};
fm[1].split('\n').forEach(l => { const m = l.match(/^(\w+):\s*"(.*)"$/); if (m) meta[m[1]] = m[2]; });
// Citations in PA_REPORT.md use the research files' own numbers: [12] for PA_END_TO_END.md and [C3] for
// CONNECTORS_RESEARCH.md. Here they are renumbered in order of first use, duplicates merged, and a source list added.
const srcList = f => {
  const t = fs.readFileSync(path.join(HERE, f), 'utf8'); const out = {};
  t.slice(t.indexOf('## Sources')).replace(/^(\d+)\. (.+)$/gm, (_, n, v) => { out[n] = v.replace(/\*\*|`/g, '').trim(); });
  return out;
};
const SRC = { M: srcList('../pa-end-to-end/PA_END_TO_END.md'), C: srcList('../pa-integration/CONNECTORS_RESEARCH.md') };
const urlKey = v => { const u = (v.match(/https?:\/\/\S+/) || [v])[0].replace(/[.,)]+$/, ''); return u.replace(/\/+$/, '').split('/').pop().toLowerCase(); };
const refs = [], refNum = {}, byUrl = {};
const numFor = k => {
  if (refNum[k]) return refNum[k];
  const v = k[0] === 'C' ? SRC.C[k.slice(1)] : SRC.M[k];
  if (!v) throw new Error('Unknown source ' + k);
  const u = urlKey(v);
  if (byUrl[u]) return (refNum[k] = byUrl[u]);
  refs.push(v); return (refNum[k] = byUrl[u] = refs.length);
};
let mdBody = md.slice(fm[0].length).replace(/((?:\[C?\d+(?: to C?\d+)?\])+)/g, grp => {
  const ns = [];
  grp.replace(/\[(C?)(\d+)(?: to C?(\d+))?\]/g, (_, c, a, b) => { for (let i = +a; i <= +(b || a); i++) ns.push(numFor(c + i)); });
  const u = [...new Set(ns)].sort((x, y) => x - y), parts = [];
  for (let i = 0; i < u.length; i++) { let j = i; while (j + 1 < u.length && u[j + 1] === u[j] + 1) j++; parts.push(j - i >= 2 ? `${u[i]} to ${u[j]}` : u.slice(i, j + 1).join(', ')); i = j; }
  return '[' + parts.join(', ') + ']';
});
const refHtml = refs.map(v => { const m = v.match(/^(.*?)\s*(https?:\/\/\S+?)[.,]?$/); const title = m ? m[1] : v, url = m ? m[2] : '';
  const shown = url.replace(/&/g, '&amp;').replace(/([\/?=&-])/g, '$1<wbr>');
  return `<li>${title.replace(/&/g, '&amp;').replace(/</g, '&lt;')}${url ? `<br><a href="${url.replace(/&/g, '&amp;')}">${shown}</a>` : ''}</li>`; }).join('');
let body = execFileSync('pandoc', ['-f', 'markdown-smart', '-t', 'html5', '--wrap=none'], { input: mdBody }).toString();
body = body.replace(/<hr \/>/g, '').replace(/<p>Sources: /g, '<p class="source">Sources: ');

// "Terms used here" lines become a small key-terms list.
body = body.replace(/<p><em>Terms used here: ([\s\S]*?)\.?<\/em><\/p>/g, (_, list) => {
  const rows = list.split('; ').map(item => {
    const i = item.indexOf(', ');
    return `<dt>${item.slice(0, i)}</dt><dd>${item.slice(i + 2)}</dd>`;
  }).join('');
  return `<div class="terms"><p class="terms-h">Key terms</p><dl>${rows}</dl></div>`;
});

// Each figure sits where it is referenced, at full text width, with its caption, colour key and terms below it.
const SW = { agent: ['#0072B4', '#0072B4'], person: ['#C5DD6F', '#C5DD6F'], staff: ['#FFFFFF', '#8A96A0'], payer: ['#F0F1F2', '#C9D0D6'], note: ['#FFFFFF', '#0072B4'], data: ['#E3EEF6', '#0072B4'] };
const headings = [];
body = body.replace(/<p><img src="(diagrams\/([^"]+)\.svg)"[^>]*\/?><\/p>\s*<p><em>Figure (\d+)\.\s*([^<]*)<\/em><\/p>/g, (_, src, name, n, cap) => {
  const svg = fs.readFileSync(path.join(HERE, src), 'utf8').replace(/<\?xml[^>]*>/, '');
  const info = JSON.parse(fs.readFileSync(path.join(HERE, 'diagrams', name + '.json'), 'utf8'));
  const key = info.key.map(([k, t]) => `<span class="sw" style="background:${SW[k][0]};border-color:${SW[k][1]}"></span>${t}`).join('');
  return `<figure><div class="figmain"><div class="figbox">${svg}</div><figcaption><b>Figure ${n}.</b> ${cap}</figcaption></div>${key ? `<p class="figkey">${key}</p>` : ''}</figure>`;
});
body += `<h2 id="sources">Sources</h2><p class="refnote">All sources were accessed between 30 November and 2 December 2026.</p><ol class="refs">${refHtml}</ol>`;
body.replace(/<h2 id="([^"]+)">([^<]+)<\/h2>/g, (_, id, text) => headings.push({ id, text }));

const css = `
@page { size: A4; margin: 18mm 15mm 16mm 15mm; }
@page front { margin: 0; }
html, body { background: #fff; }
body { font-family: 'Noto Sans', Arial, sans-serif; color: #000; font-size: 10.8pt; font-weight: 420; line-height: 1.55; margin: 0; }
p, li, dd, figcaption { text-align: justify; hyphens: auto; }
h2 { font-size: 15.5pt; font-weight: 650; color: #000; margin: 24pt 0 8pt; break-after: avoid; }
h2:first-child { margin-top: 0; }
h3 { font-size: 11.8pt; font-weight: 650; color: #000; margin: 14pt 0 4pt; break-after: avoid; }
p { margin: 0 0 7pt; }
ul, ol { margin: 0 0 8pt; padding-left: 16pt; }
li { margin-bottom: 2.5pt; }
strong, b { font-weight: 650; }
code { font-family: 'Noto Sans', sans-serif; font-size: 9pt; }
.terms { break-after: avoid; border: 0.6pt solid #000; padding: 5pt 7pt 5pt; margin: 0 0 11pt; font-size: 9.2pt; line-height: 1.4; break-inside: avoid; }
.terms-h { font-weight: 650; margin: 0 0 3pt; color: #000; }
.terms dl, .figterms { display: grid; grid-template-columns: max-content 1fr; column-gap: 10pt; row-gap: 2pt; margin: 0; }
.terms dt, .figterms dt { font-weight: 650; color: #000; }
.terms dd, .figterms dd { margin: 0; color: #000; text-align: left; }
table { border-collapse: collapse; width: 100%; font-size: 9.5pt; line-height: 1.42; margin: 6pt 0 12pt; border: 0.75pt solid #000; }
th { font-weight: 650; text-align: left; vertical-align: top; padding: 5pt 6pt; border: 0.75pt solid #000; background: #E8EBEE; color: #000; }
td { padding: 4.5pt 6pt; border: 0.5pt solid #000; vertical-align: top; text-align: left; }
tr { break-inside: avoid; }
td:first-child { font-weight: 650; }
.source { font-size: 9pt; color: #000; }
.refs { font-size: 9pt; line-height: 1.45; padding-left: 22pt; }
.refs li { text-align: left; margin-bottom: 4pt; break-inside: avoid; }
.refs a { color: #000; text-decoration: none; font-size: 8.5pt; }
.refnote { font-size: 9pt; }
a { color: #000; }
figure { margin: 10pt 0 14pt; }
.figmain { break-inside: avoid; }
.figbox svg { display: block; width: 100%; height: auto; }
figcaption { font-size: 9.5pt; line-height: 1.45; color: #000; margin-top: 5pt; padding-top: 4pt; border-top: 0.5pt solid #9a9a9a; break-after: avoid; }
.figkey { font-size: 9pt; color: #000; margin: 4pt 0 3pt; }
.sw { display: inline-block; width: 9pt; height: 6.5pt; border: 0.75pt solid; border-radius: 1.5pt; vertical-align: -0.5pt; margin: 0 3pt 0 0; }
.sw:not(:first-child) { margin-left: 10pt; }
.figterms { font-size: 9pt; line-height: 1.4; row-gap: 1pt; }
.front { page: front; }
.cover { height: 297mm; box-sizing: border-box; padding: 26mm 24mm 24mm; display: flex; flex-direction: column; break-after: page; }
.cover img { width: 40mm; }
.cover .title { margin-top: 78mm; border-top: 2pt solid #0072B4; padding-top: 8mm; }
.cover h1 { font-size: 26pt; font-weight: 650; color: #000; margin: 0 0 5mm; line-height: 1.2; }
.cover .sub { font-size: 13pt; color: #000; line-height: 1.5; max-width: 140mm; margin: 0; }
.cover .meta { margin-top: auto; font-size: 10pt; color: #000; line-height: 1.6; }
.toc { height: 297mm; box-sizing: border-box; padding: 26mm 24mm; }
.toc h2 { margin-top: 0; }
.toc ol { list-style: none; padding: 0; margin: 10pt 0 0; font-size: 10.8pt; }
.toc li { display: flex; align-items: baseline; margin: 0; padding: 5pt 0; border-bottom: 0.25pt solid #d0d0d0; }
.toc li span:first-child { flex: 1; }
.toc li span:last-child { min-width: 14mm; text-align: right; color: #000; }
`;
const logo = 'data:image/png;base64,' + fs.readFileSync(path.join(HERE, 'assets', 'kanini_logo_dark.png')).toString('base64');
const page = inner => `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>${meta.title}</title><style>${css}</style></head><body>${inner}</body></html>`;
const cover = `<section class="front cover"><img src="${logo}" alt="KANINI"><div class="title"><h1>${meta.title}</h1><p class="sub">${meta.subtitle}</p></div><p class="meta">${meta.author}<br>${meta.date}<br>KANINI Software Solutions</p></section>`;
const toc = pages => `<section class="front toc"><h2>Contents</h2><ol>${headings.map((h, i) => `<li><span>${h.text}</span><span>${pages[i] || ''}</span></li>`).join('')}</ol></section>`;

(async () => {
  const b = await chromium.launch();
  const p = await b.newPage();
  const print = async (html, file, numbered) => {
    const f = path.join(TMP, file.replace('.pdf', '.html'));
    fs.writeFileSync(f, html);
    await p.goto('file://' + f);
    await p.evaluate(() => document.fonts.ready);
    const style = `font-family:'Noto Sans',sans-serif;font-size:7.5pt;color:#222;width:100%;padding:0 15mm;display:flex;justify-content:space-between`;
    await p.pdf({ path: path.join(TMP, file), preferCSSPageSize: true, printBackground: true, displayHeaderFooter: numbered,
      headerTemplate: `<div style="${style}"><span>${meta.title}</span><span>KANINI Software Solutions</span></div>`,
      footerTemplate: `<div style="${style};justify-content:flex-end"><span class="pageNumber"></span></div>` });
  };
  await print(page(body), 'body.pdf', true);
  // Find the page each section starts on, for the contents page.
  const text = execFileSync('pdftotext', ['-layout', path.join(TMP, 'body.pdf'), '-']).toString().split('\f');
  const norm = s => s.replace(/\s+/g, ' ').trim();
  const pages = headings.map(h => { const k = text.findIndex(t => t.split('\n').some(l => norm(l) === norm(h.text))); return k >= 0 ? k + 1 : ''; });
  await print(page(cover + toc(pages)), 'front.pdf', false);
  await b.close();
  execFileSync('pdfunite', [path.join(TMP, 'front.pdf'), path.join(TMP, 'body.pdf'), path.join(HERE, 'PA_REPORT.pdf')]);
  fs.writeFileSync(path.join(HERE, 'PA_REPORT.html'), page(cover + toc(pages) + body));
  fs.rmSync(TMP, { recursive: true, force: true });
  console.log('Wrote PA_REPORT.html and PA_REPORT.pdf');
})();
