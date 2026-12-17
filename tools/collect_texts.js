// Liste tout ce que l'app peut prononcer (textes passés à say()) et l'écrit dans tools/texts.json.
// Usage : node tools/collect_texts.js
const path = require('path'), fs = require('fs');
const { chromium } = require('playwright');
(async () => {
  const root = path.resolve(__dirname, '..');
  const b = await chromium.launch();
  const p = await b.newPage();
  await p.goto('file://' + path.join(root, 'index.html'));
  await p.waitForTimeout(500);
  const texts = await p.evaluate(() => {
    const t = new Set(window.NLT);
    document.querySelectorAll('[data-say],[data-sl],[data-th]').forEach(e => {
      for (const k of ['say', 'sl', 'th']) if (e.dataset[k]) t.add(e.dataset[k]);
    });
    t.add('Goedemorgen! Hoe gaat het met jou?');
    return [...t].map(x => String(x).trim()).filter(Boolean);
  });
  await b.close();
  const uniq = [...new Set(texts)].sort((a, b) => a.localeCompare(b, 'nl'));
  fs.writeFileSync(path.join(__dirname, 'texts.json'), JSON.stringify(uniq, null, 1) + '\n');
  console.log(uniq.length + ' textes, ' + uniq.join('').length + ' caractères');
})();
