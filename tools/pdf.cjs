// HTML -> A4-PDF mit Chromium. Meldet pro Seite den Füllgrad der Textspalten
// (Ziel 90–100 %; über 100 % wird abgeschnitten -> kürzen).
//   node tools/pdf.cjs druck/2026-11-30.html druck/2026-11-30.pdf
const { chromium } = require("playwright");
const { readFileSync } = require("node:fs");
const { pathToFileURL } = require("node:url");
const path = require("node:path");

(async () => {
  const [, , htmlPfad, pdfPfad] = process.argv;
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 711, height: 1047 } }); // A4-Satzspiegel bei 96 dpi
  await page.goto(pathToFileURL(path.resolve(htmlPfad)).href, { waitUntil: "load" });
  await page.emulateMedia({ media: "print" });
  await page.evaluate(() => document.fonts.ready);
  // Füllgrad = unterster Punkt irgendeines Inhalts in den Spalten / verfügbare Höhe.
  // Über 100 % heißt: etwas ragt unten heraus und wird abgeschnitten.
  const fuell = await page.evaluate(() =>
    [...document.querySelectorAll(".seite > .spalten")].map((el) => {
      const box = el.getBoundingClientRect();
      let unten = box.top;
      el.querySelectorAll("p, li, h2, figure, footer, img, div").forEach((k) => {
        const r = k.getBoundingClientRect();
        if (r.height > 0) unten = Math.max(unten, r.bottom);
      });
      return Math.round(((unten - box.top) / box.height) * 100);
    })
  );
  await page.pdf({ path: pdfPfad, format: "A4", printBackground: true, preferCSSPageSize: true });
  await browser.close();
  const seiten = (readFileSync(pdfPfad).toString("latin1").match(/\/Type\s*\/Page[^s]/g) || []).length;
  console.log(`${pdfPfad}: ${seiten} Seite(n)`);
  fuell.forEach((p, i) => {
    const hinweis = p > 100 ? "LÄUFT ÜBER – kürzen!" : p < 88 ? "zu leer – ergänzen oder verlängern" : "gut";
    console.log(`  Seite ${i + 1}: Textspalten zu ${p} % gefüllt (${hinweis})`);
  });
  if (seiten > 2) console.log("WARNUNG: mehr als 2 Seiten.");
})();
