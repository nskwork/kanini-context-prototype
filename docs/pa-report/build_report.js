// Builds PA_REPORT.html and PA_REPORT.pdf from PA_REPORT.md and the SVG diagrams.
// Usage (from this folder): node build_report.js
// Needs pandoc and Playwright with Chromium; Poppins and Open Sans installed.
const { execFileSync } = require('child_process');
const fs = require('fs'), path = require('path');
const { chromium } = require('playwright');

const HERE = __dirname;
const md = fs.readFileSync(path.join(HERE, 'PA_REPORT.md'), 'utf8');
const meta = {};
const fm = md.match(/^---\n([\s\S]*?)\n---\n/);
fm[1].split('\n').forEach(l => { const m = l.match(/^(\w+):\s*"(.*)"$/); if (m) meta[m[1]] = m[2]; });
let body = execFileSync('pandoc', ['-f', 'markdown', '-t', 'html5', '--wrap=none'], { input: md.slice(fm[0].length) }).toString();

// Split into sections at each <h2>; move each figure to the end of its section, on its own landscape page.
const parts = body.split(/(?=<h2)/);
body = parts.map(sec => {
  const figs = [];
  sec = sec.replace(/<p><img src="(diagrams\/[^"]+\.svg)"[^>]*\/?><\/p>\s*<p><em>(Figure[^<]*)<\/em><\/p>/g, (_, src, cap) => {
    const svg = fs.readFileSync(path.join(HERE, src), 'utf8').replace(/<\?xml[^>]*>/, '');
    figs.push(`<section class="fig"><p class="figcap">${cap}</p><div class="figbox">${svg}</div></section>`);
    return `<p class="figref">${cap.match(/Figure \d+/)[0]} follows this section, on its own page.</p>`;
  });
  sec = sec.replace(/<hr \/>\s*$/, '');
  return sec.startsWith('<h2') ? `<section class="sec">${sec}</section>${figs.join('')}` : sec + figs.join('');
}).join('');

const css = `
@page { size: A4 portrait; margin: 18mm 18mm 20mm 18mm; }
@page land { size: A4 landscape; margin: 10mm 10mm 14mm 10mm; }
:root { --blue:#0072B4; --ink:#231F20; --muted:#6B7780; --mist:#F0F1F2; --bud:#C5DD6F; }
html { background:#fff; }
body { font-family:'Open Sans', sans-serif; color:var(--ink); font-size:10.5pt; line-height:1.55; margin:0; }
h1,h2,h3 { font-family:'Poppins', sans-serif; color:var(--ink); line-height:1.25; }
h2 { break-after:avoid; color:var(--blue); font-size:17pt; font-weight:600; margin:0 0 6pt; padding-bottom:6pt; border-bottom:2px solid var(--blue); }
h3 { break-after:avoid; font-size:12pt; font-weight:600; margin:16pt 0 4pt; }
p { margin:0 0 8pt; }
ul,ol { margin:0 0 8pt; padding-left:18pt; }
li { margin-bottom:3pt; }
strong { font-weight:700; }
code { font-family:'Open Sans', sans-serif; font-size:9.5pt; background:var(--mist); padding:0 3pt; border-radius:2pt; }
hr { display:none; }
.sec { break-before:page; }
.sec > p:first-of-type em { display:block; background:var(--mist); border-left:3px solid var(--blue); padding:6pt 9pt; font-style:normal; font-size:9.5pt; color:#3a4249; margin-bottom:6pt; }
.figref { font-size:9.5pt; color:var(--muted); font-style:italic; }
table { border-collapse:collapse; width:100%; font-size:9pt; line-height:1.4; margin:6pt 0 10pt; break-inside:auto; }
th { background:var(--blue); color:#fff; font-family:'Poppins', sans-serif; font-weight:600; text-align:left; padding:5pt 6pt; }
td { padding:5pt 6pt; border-bottom:1px solid #D5DADE; vertical-align:top; }
tr:nth-child(even) td { background:#F7F8F9; }
tr { break-inside:avoid; }
.fig { page:land; break-before:page; break-after:page; display:flex; flex-direction:column; height:186mm; }
.figcap { font-family:'Poppins', sans-serif; font-weight:600; font-size:12pt; color:var(--blue); margin:0 0 4mm; }
.figbox { flex:1; min-height:0; display:flex; justify-content:center; align-items:flex-start; }
.figbox svg { max-width:100%; max-height:100%; width:auto; height:auto; }
.cover { height:257mm; display:flex; flex-direction:column; }
.cover img { width:52mm; }
.cover .band { margin-top:70mm; border-left:6px solid var(--blue); padding-left:10mm; }
.cover h1 { font-size:30pt; font-weight:700; margin:0 0 6mm; }
.cover .sub { font-size:13pt; color:#3a4249; line-height:1.45; max-width:150mm; margin:0; }
.cover .meta { margin-top:auto; font-size:10.5pt; color:var(--muted); }
.cover .meta b { color:var(--ink); }
`;
const logo = 'data:image/png;base64,' + fs.readFileSync(path.join(HERE, 'assets', 'kanini_logo_dark.png')).toString('base64');
const html = `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>${meta.title}</title><style>${css}</style></head><body>
<section class="cover"><img src="${logo}" alt="KANINI"><div class="band"><h1>${meta.title}</h1><p class="sub">${meta.subtitle}</p></div>
<p class="meta"><b>${meta.author}</b><br>${meta.date}<br>KANINI Software Solutions</p></section>
${body}</body></html>`;
fs.writeFileSync(path.join(HERE, 'PA_REPORT.html'), html);

(async () => {
  const b = await chromium.launch();
  const p = await b.newPage();
  await p.goto('file://' + path.join(HERE, 'PA_REPORT.html'));
  await p.evaluate(() => document.fonts.ready);
  const foot = `<div style="width:100%;font-family:'Open Sans',sans-serif;font-size:7.5pt;color:#6B7780;padding:0 12mm;display:flex;justify-content:space-between"><span>Prior authorization, end to end</span><span><span class="pageNumber"></span> of <span class="totalPages"></span></span></div>`;
  await p.pdf({ path: path.join(HERE, 'PA_REPORT.pdf'), preferCSSPageSize: true, printBackground: true, displayHeaderFooter: true, headerTemplate: '<span></span>', footerTemplate: foot });
  await b.close();
  console.log('Wrote PA_REPORT.html and PA_REPORT.pdf');
})();
