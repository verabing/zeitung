// HTML -> A4-PDF mit Chromium. Gibt die Seitenzahl aus; warnt bei mehr als 2 Seiten.
//   node tools/pdf.cjs druck/2026-11-28.html druck/2026-11-28.pdf
const { chromium } = require("playwright");
const { readFileSync } = require("node:fs");
const { pathToFileURL } = require("node:url");
const path = require("node:path");

(async () => {
  const [, , htmlPfad, pdfPfad] = process.argv;
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.goto(pathToFileURL(path.resolve(htmlPfad)).href, { waitUntil: "load" });
  await page.pdf({ path: pdfPfad, format: "A4", printBackground: true, preferCSSPageSize: true });
  await browser.close();
  const seiten = (readFileSync(pdfPfad).toString("latin1").match(/\/Type\s*\/Page[^s]/g) || []).length;
  console.log(`${pdfPfad}: ${seiten} Seite(n)`);
  if (seiten > 2) console.log("WARNUNG: mehr als 2 Seiten – bitte kürzen.");
})();
