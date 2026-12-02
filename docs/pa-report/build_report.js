// Builds PA_REPORT.html and PA_REPORT.pdf from PA_REPORT.md and the SVG diagrams.
// Usage (from this folder): node build_report.js
// Needs pandoc, pdftotext and pdfunite (poppler), and Playwright with Chromium.
// Fonts: Bitstream Charter (body) and Open Sans (headings, diagrams), installed locally.
const { execFileSync } = require('child_process');
const fs = require('fs'), os = require('os'), path = require('path');
const { chromium } = require('playwright');

const HERE = __dirname;
const TMP = fs.mkdtempSync(path.join(os.tmpdir(), 'pa-report-'));
const md = fs.readFileSync(path.join(HERE, 'PA_REPORT.md'), 'utf8');
const fm = md.match(/^---\n([\s\S]*?)\n---\n/);
const meta = {};
fm[1].split('\n').forEach(l => { const m = l.match(/^(\w+):\s*"(.*)"$/); if (m) meta[m[1]] = m[2]; });
let body = execFileSync('pandoc', ['-f', 'markdown-smart', '-t', 'html5', '--wrap=none'], { input: md.slice(fm[0].length) }).toString();
body = body.replace(/<hr \/>/g, '').replace(/<p>Sources: /g, '<p class="source">Sources: ');

// "Terms used here" lines become a small key-terms list.
body = body.replace(/<p><em>Terms used here: ([\s\S]*?)\.?<\/em><\/p>/g, (_, list) => {
  const rows = list.split('; ').map(item => {
    const i = item.indexOf(', ');
    return `<dt>${item.slice(0, i)}</dt><dd>${item.slice(i + 2)}</dd>`;
  }).join('');
  return `<div class="terms"><p class="terms-h">Key terms</p><dl>${rows}</dl></div>`;
});

// Each figure moves to the end of its section, on its own landscape page, with its caption below.
const headings = [];
body = body.split(/(?=<h2)/).map(sec => {
  const figs = [];
  sec = sec.replace(/<p><img src="(diagrams\/[^"]+\.svg)"[^>]*\/?><\/p>\s*<p><em>(Figure (\d+)\.\s*)([^<]*)<\/em><\/p>/g, (_, src, lab, n, cap) => {
    const svg = fs.readFileSync(path.join(HERE, src), 'utf8').replace(/<\?xml[^>]*>/, '');
    figs.push(`<figure><div class="figbox">${svg}</div><figcaption><b>Figure ${n}.</b> ${cap}</figcaption></figure>`);
    return '';
  });
  const h = sec.match(/^<h2 id="([^"]+)">([^<]+)<\/h2>/);
  if (h) headings.push({ id: h[1], text: h[2] });
  return sec + figs.join('');
}).join('');

const css = `
@page { size: A4 portrait; margin: 24mm 22mm 22mm 22mm; }
@page land { size: A4 landscape; margin: 16mm 14mm 16mm 14mm; }
@page front { margin: 0; }
html, body { background: #fff; }
body { font-family: 'Bitstream Charter', 'Charter', Georgia, serif; color: #1a1a1a; font-size: 10.5pt; line-height: 1.5; margin: 0; }
h1, h2, h3, th, figcaption, .terms, .toc, .cover, dt { font-family: 'Open Sans', Arial, sans-serif; }
h2 { font-size: 15pt; font-weight: 600; color: #111; margin: 22pt 0 8pt; break-after: avoid; }
h2:first-child { margin-top: 0; }
h3 { font-size: 11pt; font-weight: 600; color: #111; margin: 14pt 0 4pt; break-after: avoid; }
p { margin: 0 0 7pt; }
ul, ol { margin: 0 0 8pt; padding-left: 16pt; }
li { margin-bottom: 2.5pt; }
code { font-family: 'Open Sans', sans-serif; font-size: 9pt; }
.terms { border-top: 0.75pt solid #1a1a1a; border-bottom: 0.5pt solid #9a9a9a; padding: 5pt 0 4pt; margin: 0 0 11pt; font-size: 8.5pt; line-height: 1.35; break-inside: avoid; }
.terms-h { font-weight: 600; margin: 0 0 3pt; color: #111; }
.terms dl { display: grid; grid-template-columns: max-content 1fr; column-gap: 10pt; row-gap: 2pt; margin: 0; }
.terms dt { font-weight: 600; color: #111; }
.terms dd { margin: 0; color: #333; }
table { border-collapse: collapse; width: 100%; font-size: 9pt; line-height: 1.38; margin: 6pt 0 12pt; border-top: 0.75pt solid #1a1a1a; border-bottom: 0.75pt solid #1a1a1a; }
th { font-weight: 600; font-size: 8.5pt; text-align: left; padding: 5pt 6pt 4pt; border-bottom: 0.5pt solid #1a1a1a; color: #111; }
td { padding: 4pt 6pt; border-bottom: 0.25pt solid #c8c8c8; vertical-align: top; }
tr:last-child td { border-bottom: none; }
tr { break-inside: avoid; }
td:first-child { font-weight: 700; }
.source { font-family: 'Open Sans', sans-serif; font-size: 8pt; color: #444; }
figure { page: land; break-before: page; break-after: page; margin: 0; height: 176mm; display: flex; flex-direction: column; }
.figbox { flex: 1; min-height: 0; display: flex; justify-content: center; align-items: center; }
.figbox svg { max-width: 100%; max-height: 100%; width: auto; height: auto; }
figcaption { font-size: 9pt; color: #1a1a1a; margin-top: 4mm; padding-top: 2mm; border-top: 0.5pt solid #9a9a9a; }
.front { page: front; }
.cover { height: 297mm; box-sizing: border-box; padding: 26mm 24mm 24mm; display: flex; flex-direction: column; break-after: page; }
.cover img { width: 40mm; }
.cover .title { margin-top: 78mm; border-top: 2pt solid #0072B4; padding-top: 8mm; }
.cover h1 { font-size: 26pt; font-weight: 600; color: #111; margin: 0 0 5mm; line-height: 1.2; }
.cover .sub { font-family: 'Bitstream Charter', Georgia, serif; font-size: 13pt; color: #333; line-height: 1.45; max-width: 140mm; margin: 0; }
.cover .meta { margin-top: auto; font-size: 9.5pt; color: #333; line-height: 1.6; }
.toc { height: 297mm; box-sizing: border-box; padding: 26mm 24mm; }
.toc h2 { margin-top: 0; }
.toc ol { list-style: none; padding: 0; margin: 10pt 0 0; font-size: 10pt; }
.toc li { display: flex; align-items: baseline; margin: 0; padding: 5pt 0; border-bottom: 0.25pt solid #d0d0d0; }
.toc li span:first-child { flex: 1; }
.toc li span:last-child { min-width: 14mm; text-align: right; color: #333; }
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
    const style = `font-family:'Open Sans',sans-serif;font-size:7.5pt;color:#555;width:100%;padding:0 14mm;display:flex;justify-content:space-between`;
    await p.pdf({ path: path.join(TMP, file), preferCSSPageSize: true, printBackground: true, displayHeaderFooter: numbered,
      headerTemplate: `<div style="${style}"><span>${meta.title}</span><span>KANINI Software Solutions</span></div>`,
      footerTemplate: `<div style="${style};justify-content:flex-end"><span class="pageNumber"></span></div>` });
  };
  await print(page(body), 'body.pdf', true);
  // Find the page each section starts on, for the contents page.
  const text = execFileSync('pdftotext', ['-layout', path.join(TMP, 'body.pdf'), '-']).toString().split('\f');
  const norm = s => s.replace(/\s+/g, ' ').trim();
  const pages = headings.map(h => { const k = text.findIndex(t => norm(t).includes(norm(h.text))); return k >= 0 ? k + 1 : ''; });
  await print(page(cover + toc(pages)), 'front.pdf', false);
  await b.close();
  execFileSync('pdfunite', [path.join(TMP, 'front.pdf'), path.join(TMP, 'body.pdf'), path.join(HERE, 'PA_REPORT.pdf')]);
  fs.writeFileSync(path.join(HERE, 'PA_REPORT.html'), page(cover + toc(pages) + body));
  fs.rmSync(TMP, { recursive: true, force: true });
  console.log('Wrote PA_REPORT.html and PA_REPORT.pdf');
})();
