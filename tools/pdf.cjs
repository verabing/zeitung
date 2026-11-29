// HTML -> A4-PDF mit Chromium, plus Satzbericht für die Redaktion:
//  - pro Block: Luft unter dem Text (mm) -> verlängern/kürzen, damit nebeneinanderstehende
//    Blöcke gleich hoch enden
//  - pro Seite: Rest unten (mm) bzw. Überlauf -> Text ergänzen/kürzen
//   node tools/pdf.cjs druck/2026-11-30.html druck/2026-11-30.pdf
const { chromium } = require("playwright");
const { readFileSync } = require("node:fs");
const { pathToFileURL } = require("node:url");
const path = require("node:path");

(async () => {
  const [, , htmlPfad, pdfPfad] = process.argv;
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 711, height: 1047 } }); // A4-Satzspiegel, 96 dpi
  await page.goto(pathToFileURL(path.resolve(htmlPfad)).href, { waitUntil: "load" });
  await page.emulateMedia({ media: "print" });
  await page.evaluate(() => document.fonts.ready);
  const bericht = await page.evaluate(() => {
    const MM = 96 / 25.4;
    const unterkante = (el) => {
      let u = el.getBoundingClientRect().top;
      el.querySelectorAll("p, li, h2, footer, div.kasten-grau").forEach((k) => {
        const r = k.getBoundingClientRect();
        if (r.height > 0) u = Math.max(u, r.bottom);
      });
      return u;
    };
    return [...document.querySelectorAll(".seite")].map((seite, i) => {
      const raster = seite.querySelector(".raster");
      if (!raster) return null;
      const bloecke = [...raster.querySelectorAll(":scope > .block")];
      // Zeilen des Rasters: Blöcke mit gleicher Oberkante
      const zeilen = {};
      bloecke.forEach((b) => {
        const top = Math.round(b.getBoundingClientRect().top);
        (zeilen[top] = zeilen[top] || []).push(b);
      });
      const luft = [];
      Object.values(zeilen).forEach((reihe) => {
        if (reihe.length < 2) return;
        const enden = reihe.map(unterkante);
        const max = Math.max(...enden);
        reihe.forEach((b, j) => {
          const mm = Math.round((max - enden[j]) / MM);
          if (mm >= 4) luft.push(`„${b.dataset.name}“ (Breite ${b.className.match(/b(\d)/)[1]}): ${mm} mm kürzer als der Nachbar`);
        });
      });
      const ende = Math.max(...bloecke.map(unterkante));
      const grenze = (seite.querySelector(".comic") || null)
        ? seite.querySelector(".comic").getBoundingClientRect().top - 2 * MM
        : seite.getBoundingClientRect().bottom;
      const rest = Math.round((grenze - ende) / MM);
      return { seite: i + 1, rest, luft };
    }).filter(Boolean);
  });
  await page.pdf({ path: pdfPfad, format: "A4", printBackground: true, preferCSSPageSize: true });
  await browser.close();
  const seiten = (readFileSync(pdfPfad).toString("latin1").match(/\/Type\s*\/Page[^s]/g) || []).length;
  console.log(`${pdfPfad}: ${seiten} Seite(n)`);
  for (const s of bericht) {
    const lage = s.rest < 0 ? `LÄUFT ${-s.rest} mm ÜBER – kürzen!` : s.rest > 8 ? `${s.rest} mm frei unten – ergänzen` : `gut (${s.rest} mm Rest)`;
    console.log(`  Seite ${s.seite}: ${lage}`);
    s.luft.forEach((l) => console.log(`    Luft: ${l}`));
  }
  console.log("  Faustregel: 1 mm Höhe ≈ 1,7 Wörter pro Textspalte (Breite 2 = 2 Spalten, Breite 3 = 3 Spalten).");
  if (seiten > 2) console.log("WARNUNG: mehr als 2 Seiten.");
})();
