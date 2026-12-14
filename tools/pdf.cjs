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
  // Keine freien Drittel (Rückmeldung 3.12.2026: Artikel über 2 von 3 Spalten, daneben nichts;
  // „Kurz notiert“ über 2 Spalten, daneben leer). Bleibt in einer Rasterzeile Platz frei, wird
  // der längste Block dieser Zeile verbreitert – sein Text läuft dann in mehr Spalten.
  const verbreitert = await page.evaluate(() => {
    const out = [];
    document.querySelectorAll(".raster").forEach((raster) => {
      for (let runde = 0; runde < 12; runde++) {
        const zeilen = {};
        raster.querySelectorAll(":scope > .block").forEach((b) => {
          const top = Math.round(b.getBoundingClientRect().top);
          (zeilen[top] = zeilen[top] || []).push(b);
        });
        const breite = (b) => +b.className.match(/\bb(\d)\b/)[1];
        const reihe = Object.values(zeilen).find((r) => r.reduce((s, b) => s + breite(b), 0) < 3);
        if (!reihe) break;
        const frei = 3 - reihe.reduce((s, b) => s + breite(b), 0);
        const b = reihe.reduce((x, y) => (y.getBoundingClientRect().height > x.getBoundingClientRect().height ? y : x));
        const neu = breite(b) + frei;
        b.className = b.className.replace(/\bb\d\b/, "b" + neu);
        out.push(`„${b.dataset.name}“ auf Breite ${neu} verbreitert (sonst ${frei} Drittel leer)`);
      }
    });
    return out;
  });
  // Sicherheitsnetz: Ragt Text unten heraus (z. B. weil der Tageskasten mit echten Daten
  // höher ist als im Probesatz), wird das Raster dieser Seite schrittweise leicht verkleinert
  // (bis 82 %), statt Text abzuschneiden. 14.12.2026: Bei 88 % war Schluss, Seite 1 lief
  // trotzdem 19 mm über und KI kompakt brach mitten im Satz ab.
  const verkleinert = await page.evaluate(() => {
    const out = [];
    document.querySelectorAll(".seite").forEach((seite, i) => {
      const raster = seite.querySelector(".raster");
      if (!raster) return;
      const grenze = () => (seite.querySelector(".comic")
        ? seite.querySelector(".comic").getBoundingClientRect().top - 6
        : seite.getBoundingClientRect().bottom - 2);
      const unten = () => Math.max(...[...raster.querySelectorAll("p, li, h2, footer, svg, .kasten-grau")]
        .map((k) => k.getBoundingClientRect().bottom));
      let z = 1;
      while (unten() > grenze() && z > 0.825) {
        z = Math.round((z - 0.02) * 100) / 100;
        raster.style.zoom = z;
      }
      if (unten() > grenze()) out.push(`WARNUNG: Seite ${i + 1} läuft trotz 82 % noch über – Text wird abgeschnitten!`);
      if (z < 1) out.push(`Seite ${i + 1}: Text auf ${Math.round(z * 100)} % verkleinert, damit nichts abgeschnitten wird`);
    });
    return out;
  });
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
  verbreitert.forEach((v) => console.log("  AUTOMATIK: " + v + " – Breiten im JSON so wählen, dass jede Zeile 3 Drittel füllt."));
  verkleinert.forEach((v) => console.log("  HINWEIS: " + v + " – beim nächsten Mal etwas kürzer schreiben."));
  if (seiten > 2) console.log("WARNUNG: mehr als 2 Seiten.");
})();
