#!/usr/bin/env python3
"""Setzt die Zeitung: ausgabe/<datum>.json (Redaktion) + frische Fakten -> druck/<datum>.html (+ PDF).

    python tools/build.py                    # heute, holt Fakten live
    python tools/build.py --datum 2026-11-28 --fakten beispiel/fakten.json --pdf

Fehlt die Redaktionsausgabe des Tages, erscheint eine Notausgabe nur mit dem Tageskasten.
"""
import argparse
import base64
import datetime as dt
import html
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fakten as F  # noqa: E402

ROOT = F.ROOT
WOCHENTAGE = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]
MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August",
          "September", "Oktober", "November", "Dezember"]
e = html.escape


def datum_lang(d):
    return f"{WOCHENTAGE[d.weekday()]}, {d.day}. {MONATE[d.month - 1]} {d.year}"


def quellen_html(quellen):
    if not quellen:
        return ""
    namen = ", ".join(e(q.get("name") or q.get("url", "")) for q in quellen)
    return f'<p class="quelle">Quelle: {namen}</p>'


def artikel_html(a, klasse="artikel"):
    teile = [f'<article class="{klasse}">']
    if a.get("ressort"):
        teile.append(f'<p class="ressort">{e(a["ressort"])}</p>')
    if a.get("update_zu"):
        teile.append(f'<p class="update">↻ Update zu „{e(a["update_zu"])}“</p>')
    teile.append(f'<h2>{e(a["titel"])}</h2>')
    if a.get("unterzeile"):
        teile.append(f'<p class="unterzeile">{e(a["unterzeile"])}</p>')
    if a.get("illustration_svg"):
        teile.append(f'<figure class="illu">{a["illustration_svg"]}</figure>')
    teile.append(f'<div class="text">{a["text_html"]}</div>')  # von der Redaktion erzeugtes HTML
    teile.append(quellen_html(a.get("quellen")))
    teile.append("</article>")
    return "\n".join(teile)


def tageskasten(f):
    k = []
    # Wetter
    w = ['<section class="kasten"><h3>Wetter</h3>']
    for o in f.get("wetter") or []:
        z = " · ".join(f'{h} Uhr {v["temp"]}° {e(v["text"])}' for h, v in o["zeiten"].items())
        w.append(f'<p><b>{e(o["ort"])}</b> {o["min"]}° bis {o["max"]}°'
                 f'{", " + str(o["niederschlag_mm"]).replace(".", ",") + " mm" if o["niederschlag_mm"] else ""}'
                 f'<br><span class="klein">{z}</span></p>')
    if not f.get("wetter"):
        w.append('<p class="klein">Wetterdaten heute nicht erreichbar.</p>')
    if any(o.get("glaettegefahr") for o in f.get("wetter") or []):
        w.append('<p class="hinweis">⚠ Glättegefahr – Wege können vereist sein.</p>')
    for t in f.get("warnungen") or []:
        w.append(f'<p class="hinweis">⚠ {e(t)}</p>')
    w.append('<p class="quelle">MET Norway</p></section>')
    k.append("".join(w))

    # Unterwegs
    s = ['<section class="kasten"><h3>Unterwegs</h3>']
    st = f.get("stoerungen")
    if st is None:
        s.append('<p class="klein">Störungsdaten nicht erreichbar.</p>')
    elif not st:
        s.append("<p>Linie 5: keine gemeldeten Störungen.</p>")
    else:
        for x in st[:4]:
            s.append(f'<p><b>{e(x["wo"] or "")}</b>: {e(x["titel"])}</p>')
    s.append('<p class="quelle">Entur/Ruter, Stand beim Druck</p></section>')
    k.append("".join(s))

    # Geburtstage
    g = ['<section class="kasten"><h3>Geburtstage</h3>']
    gb = f.get("geburtstage") or []
    if not gb:
        g.append('<p class="klein">Heute und in den nächsten Tagen keine.</p>')
    for p in gb:
        wann = "Heute" if p["in_tagen"] == 0 else "Morgen" if p["in_tagen"] == 1 else \
            WOCHENTAGE[dt.date.fromisoformat(p["datum"]).weekday()]
        alter = f' ({p["wird"]})' if p.get("wird") else ""
        klasse = ' class="heute"' if p["in_tagen"] == 0 else ""
        g.append(f'<p{klasse}><b>{wann}:</b> {e(p["name"])}{alter}</p>')
    g.append("</section>")
    k.append("".join(g))

    # Heute vor x Jahren
    h = ['<section class="kasten"><h3>Heute vor …</h3>']
    for x in (f.get("heute_vor") or [])[:2]:
        h.append(f'<p><b>{x["vor"]} Jahren</b> ({x["jahr"]}): {e(x["text"])}</p>')
    if not f.get("heute_vor"):
        h.append('<p class="klein">Heute keine Daten.</p>')
    h.append('<p class="quelle">Wikipedia</p></section>')
    k.append("".join(h))
    return '<div class="tageskasten">' + "\n".join(k) + "</div>"


def baue_html(d, f, a):
    css = (ROOT / "vorlage" / "zeitung.css").read_text(encoding="utf-8")
    font = ROOT / "vorlage" / "fonts" / "UnifrakturMaguntia.woff2"
    if font.exists():  # Fraktur-Schrift für den Titel, eingebettet (OFL-Lizenz)
        css = ("@font-face { font-family: 'Fraktur'; src: url(data:font/woff2;base64,"
               + base64.b64encode(font.read_bytes()).decode() + ") format('woff2'); }\n" + css)
    nr = (a or {}).get("ausgabe_nr")
    kopf = (f'<header class="kopf"><div class="titelzeile">'
            f'<span class="links">{e(datum_lang(d))}</span>'
            f'<h1>Fraukes Frühkurier</h1>'
            f'<span class="rechts">{"Nr. " + str(nr) + " · " if nr else ""}Ammerud · Oslo</span></div></header>')
    rumpf = []
    if a:
        if a.get("aufmacher"):
            rumpf.append(artikel_html(a["aufmacher"], "artikel aufmacher"))
        for schluessel, etikett in (("tag_des", "Heute ist"), ("gute_nachricht", "Gute Nachricht des Tages")):
            r = a.get(schluessel)
            if r:
                q = f'<p class="quelle">Quelle: {e(r["quelle"])}</p>' if r.get("quelle") else ""
                rumpf.append(f'<section class="rubrik"><p class="ressort">{etikett}</p>'
                             f'<h2>{e(r["titel"])}</h2><p>{e(r["text"])}</p>{q}</section>')
        for art in a.get("artikel", []):
            rumpf.append(artikel_html(art))
        if a.get("termine") and a["termine"].get("eintraege"):
            t = a["termine"]
            zeilen = "".join(
                f'<li><b>{e(x["was"])}</b>'
                + (("<br>" + " · ".join(e(x[k]) for k in ("wann", "wo", "info") if x.get(k))) if any(x.get(k) for k in ("wann", "wo", "info")) else "")
                + f'{" <span class=quelle>(" + e(x["quelle"]) + ")</span>" if x.get("quelle") else ""}</li>'
                for x in t["eintraege"])
            rumpf.append(f'<section class="termine"><p class="ressort">{e(t.get("titel", "Oslo erleben"))}</p>'
                         f'<ul>{zeilen}</ul></section>')
        if a.get("spekulation"):
            sp = a["spekulation"]
            einordnung = sp.get("einordnung") or sp.get("glaubwuerdigkeit")
            rumpf.append(
                '<aside class="spekulation"><p class="ressort">✦ Jenseits des Messbaren · spekulativ</p>'
                f'<h2>{e(sp["titel"])}</h2><div class="text">{sp["text_html"]}</div>'
                f'{"<p class=klein><b>Einordnung:</b> " + e(einordnung) + "</p>" if einordnung else ""}'
                f'{quellen_html(sp.get("quellen"))}</aside>')
        if a.get("zitat"):
            z = a["zitat"]
            rumpf.append(f'<blockquote class="zitat"><p class="ressort">Zitat des Tages</p><p>„{e(z["text"])}“</p>'
                         f'<footer>— {e(z.get("autor", ""))}</footer></blockquote>')
        if a.get("notiz"):
            rumpf.append(f'<p class="notiz">{e(a["notiz"])}</p>')
    else:
        rumpf.append('<p class="notiz">Die Redaktion hat heute verschlafen – '
                     "hier nur der Tageskasten. Morgen wieder mit Artikeln.</p>")
    comic = ""
    if a and a.get("comic"):
        c = a["comic"]
        bild = ROOT / "druck" / f"{d.isoformat()}-comic.jpg"
        texte = "".join(f'<p>{e(p.get("text", ""))}</p>' for p in c.get("panels", []))
        if bild.exists():
            inhalt = f'<img src="{bild.name}" alt="">'
        elif c.get("svg"):
            inhalt = c["svg"]
        else:
            inhalt = '<div class="comic-leer">[ Hier erscheint beim Druck der gezeichnete Comic ]</div>'
        comic = (f'<section class="comic"><h3>{e(c.get("titel", "Der Morgenstrip"))}</h3>'
                 f'{inhalt}<div class="comic-texte">{texte}</div></section>')
    fehler = ""
    if f.get("fehler"):
        fehler = f'<p class="technik">Technik: {e("; ".join(f["fehler"]))[:300]}</p>'
    return f"""<!doctype html>
<html lang="de"><head><meta charset="utf-8"><title>Fraukes Frühkurier {d.isoformat()}</title>
<style>{css}</style></head>
<body>
{kopf}
{tageskasten(f)}
<main class="spalten">
{chr(10).join(rumpf)}
</main>
{comic}
{fehler}
</body></html>"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--datum")
    ap.add_argument("--fakten", help="Fakten aus Datei statt live holen (Test)")
    ap.add_argument("--ausgabe", help="Redaktions-JSON aus anderer Datei (Test)")
    ap.add_argument("--pdf", action="store_true", help="zusätzlich PDF erzeugen")
    a = ap.parse_args()
    d = dt.date.fromisoformat(a.datum) if a.datum else dt.datetime.now(F.TZ).date()

    f = json.loads(Path(a.fakten).read_text(encoding="utf-8")) if a.fakten else F.sammle(d)
    pfad = Path(a.ausgabe) if a.ausgabe else ROOT / "ausgabe" / f"{d.isoformat()}.json"
    ausgabe = json.loads(pfad.read_text(encoding="utf-8")) if pfad.exists() else None
    if ausgabe is None:
        print(f"Hinweis: {pfad.name} fehlt – Notausgabe.", file=sys.stderr)

    (ROOT / "druck").mkdir(exist_ok=True)
    out = ROOT / "druck" / f"{d.isoformat()}.html"
    out.write_text(baue_html(d, f, ausgabe), encoding="utf-8")
    print(out)
    if a.pdf:
        pdf = out.with_suffix(".pdf")
        subprocess.run(["node", str(ROOT / "tools" / "pdf.cjs"), str(out), str(pdf)], check=True)


if __name__ == "__main__":
    main()
