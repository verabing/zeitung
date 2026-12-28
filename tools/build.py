#!/usr/bin/env python3
"""Setzt die Zeitung: ausgabe/<datum>.json (Redaktion) + frische Fakten -> druck/<datum>.html (+ PDF).

    python tools/build.py                    # heute, holt Fakten live
    python tools/build.py --datum 2026-11-28 --fakten beispiel/fakten.json --pdf

Fehlt die Redaktionsausgabe des Tages, erscheint eine Notausgabe nur mit dem Tageskasten.
"""
import argparse
import re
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


try:  # Silbentrennung selbst einfügen – Chromium auf GitHub hat keine deutschen Trennmuster
    import pyphen
    _TRENNER = pyphen.Pyphen(lang="de_DE")
except ImportError:  # ohne pyphen: Browser-Trennung (falls vorhanden)
    _TRENNER = None


def trenne(html_text):
    """Fügt weiche Trennstellen (&shy;) in Wörter ab 8 Buchstaben ein – nur im Text, nicht in Tags."""
    if not _TRENNER:
        return html_text
    def wort(m):
        return _TRENNER.inserted(m.group(0), hyphen="\u00ad")
    teile = re.split(r"(<[^>]+>)", html_text)
    return "".join(t if t.startswith("<") else re.sub(r"[A-Za-zÄÖÜäöüßÆØÅæøåéè]{8,}", wort, t) for t in teile)


def datum_lang(d):
    return f"{WOCHENTAGE[d.weekday()]}, {d.day}. {MONATE[d.month - 1]} {d.year}"


def qr_svg(url):
    """Kleiner QR-Code (SVG) zur Quelle – mit dem Handy scannen, um den Originalartikel zu öffnen."""
    try:
        import io
        import qrcode
        import qrcode.image.svg
    except ImportError:
        return ""
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_L, border=0,
                       image_factory=qrcode.image.svg.SvgPathImage)
    qr.add_data(url)
    puffer = io.BytesIO()
    qr.make_image().save(puffer)
    svg = puffer.getvalue().decode()
    svg = svg[svg.index("<svg"):]
    return re.sub(r'width="[^"]+" height="[^"]+"', 'class="qr"', svg, count=1)


def quellen_html(quellen):
    if not quellen:
        return ""
    namen = ", ".join(e(q.get("name") or q.get("url", "")) for q in quellen)
    url = next((q["url"] for q in quellen if str(q.get("url", "")).startswith("http")), None)
    qr = qr_svg(url) if url else ""
    return f'<div class="quellzeile"><p class="quelle">Quelle: {namen}</p>{qr}</div>'


STANDARDBREITE = {"aufmacher": 3, "artikel": 2, "gute_nachricht": 1, "termine": 1, "spekulation": 1, "zitat": 3,
                  "kurz": 1, "natur": 1, "quiz": 1, "ki_kompakt": 1, "lernecke": 2}


def block(typ, inhalt, breite=None, name=""):
    """Ein Modul im Seitenraster (Breite 1–3 Drittel). Text darin läuft in so vielen Spalten,
    wie der Block breit ist – Blöcke laufen nie ineinander über."""
    b = max(1, min(3, int(breite or STANDARDBREITE[typ])))
    return f'<div class="block b{b} {typ}" data-name="{e(name)[:40]}">{inhalt}</div>'


def infobox_html(box):
    return (f'<aside class="infobox"><p class="ressort">{e(box.get("titel", "Kurz erklärt"))}</p>'
            f'<div>{trenne(box["text_html"])}</div></aside>')


def artikel_html(a, typ="artikel"):
    teile = []
    if a.get("ressort"):
        teile.append(f'<p class="ressort">{e(a["ressort"])}</p>')
    if a.get("update_zu"):
        teile.append(f'<p class="update">↻ Update zu „{e(a["update_zu"])}“</p>')
    teile.append(f'<h2>{e(a["titel"])}</h2>')
    if a.get("unterzeile"):
        teile.append(f'<p class="unterzeile">{e(a["unterzeile"])}</p>')
    if typ == "aufmacher" and a.get("infobox"):
        # Aufmacher: Text über zwei Drittel (2 Spalten) + Infokasten im rechten Drittel
        teile.append(f'<div class="aufmacher-koerper"><div class="text">{trenne(a["text_html"])}</div>'
                     f'{infobox_html(a["infobox"])}</div>')
    else:
        teile.append(f'<div class="text">{trenne(a["text_html"])}</div>')  # von der Redaktion erzeugtes HTML
    teile.append(quellen_html(a.get("quellen")))
    return block(typ, "\n".join(teile), a.get("breite"), a["titel"])


def tageskasten(f, a):
    """Vier Spalten oben auf Seite 1. Spalte 2 teilen sich Unterwegs und Geburtstage
    (Geburtstage nur, wenn es welche gibt); Spalte 3 ist immer „Heute ist …“."""
    k = []
    # 1 Wetter – kompakt (Rückmeldung 14.12.2026: Wetter nahm zu viel Platz).
    # Nur der erste Ort mit Uhrzeiten, weitere Orte in einer Zeile, Glätte in einem Satz.
    # Aussichten und Sonne stehen in Spalte 2 unter „Unterwegs“.
    w = ['<section class="kasten"><h3>Wetter</h3>']
    orte = f.get("wetter") or []
    for i, o in enumerate(orte):
        nd = f', {str(o["niederschlag_mm"]).replace(".", ",")} mm' if o["niederschlag_mm"] else ""
        name = "Sentrum" if o["ort"] == "Oslo sentrum" else o["ort"]
        zeile = f'<b>{e(name)}</b> {o["min"]}° bis {o["max"]}°{nd}'
        if i == 0:
            z = " · ".join(f'{h} Uhr {v["temp"]}° {e(v["text"])}' for h, v in o["zeiten"].items())
            w.append(f'<p>{zeile}<br><span class="klein">{z}</span></p>')
        else:
            w.append(f'<p class="klein">{zeile}</p>')
    if not orte:
        w.append('<p class="klein">Wetterdaten heute nicht erreichbar.</p>')
    glatt, gruende, hoch = [], [], False
    for o in orte:
        if not o.get("glaettegefahr"):
            continue
        ab, bis = o.get("glaette_ab"), o.get("glaette_bis")
        if ab is not None and ab <= 7 and not bis:
            zeit = " ganztags"
        elif ab is not None:
            zeit = f" ab {ab}" + (f" bis {bis}" if bis else "") + " Uhr"
        else:
            zeit = ""
        name = "Sentrum" if o["ort"] == "Oslo sentrum" else o["ort"]
        glatt.append(f"{name}{zeit}")
        hoch = hoch or o.get("glaette_stufe", "hoch") == "hoch"
        g = o.get("glaette_grund") or "Niederschlag um 0 °C"
        if g not in gruende:
            gruende.append(g)
    if glatt:
        kopf = "Glättegefahr" if hoch else "Vorsicht, glatt"
        w.append(f'<p class="hinweis">⚠ {kopf}: {e(", ".join(glatt))} – {e("; ".join(gruende))}.</p>')
    for t in (f.get("warnungen") or [])[:2]:
        w.append(f'<p class="hinweis">⚠ {e(t)}</p>')
    w.append('<p class="quelle">MET Norway</p></section>')
    k.append("".join(w))

    # 2 Unterwegs (+ Aussichten, Sonne, Geburtstage)
    s = ['<section class="kasten"><h3>Unterwegs</h3>']
    st = f.get("stoerungen")
    if st is None:
        s.append('<p class="klein">Störungsdaten nicht erreichbar.</p>')
    elif not st:
        s.append("<p>Linie 5 ohne gemeldete Störungen.</p>")
    else:
        for x in st[:3]:
            s.append(f'<p><b>{e(x["wo"] or "")}</b>: {e(x["titel"])}</p>')
    s.append('<p class="quelle">Entur/Ruter, Stand beim Druck</p>')
    aus = next((o["aussichten"] for o in orte if o.get("aussichten")), None)
    if aus:
        s.append('<h3 class="zweit">Aussichten</h3><p class="klein aussichten">')
        zeilen = []
        for x in aus:
            nd = f', {str(x["niederschlag_mm"]).replace(".", ",")} mm' if x.get("niederschlag_mm", 0) >= 0.5 else ""
            gl = " <b>⚠ glatt</b>" if x.get("glaette") else ""
            zeilen.append(f'<b>{x["tag"]}</b> {x["min"]}/{x["max"]}° {e(x["text"])}{nd}{gl}')
        s.append("<br>".join(zeilen) + "</p>")
    so = f.get("sonne")
    if so:
        diff = so.get("diff_min")
        d_txt = f" ({'+' if diff > 0 else '−'}{abs(diff)} Min.)" if diff else ""
        s.append(f'<p class="klein">☀ {so["auf"]}–{so["unter"]} · {so["laenge_min"] // 60} Std. '
                 f'{so["laenge_min"] % 60} Min. Tag{d_txt}</p>')
    gb = f.get("geburtstage") or []
    if gb:
        s.append('<h3 class="zweit">Geburtstage</h3>')
        for p in gb[:4]:
            wann = "Heute" if p["in_tagen"] == 0 else "Morgen" if p["in_tagen"] == 1 else \
                WOCHENTAGE[dt.date.fromisoformat(p["datum"]).weekday()]
            alter = f' ({p["wird"]})' if p.get("wird") else ""
            klasse = ' class="heute"' if p["in_tagen"] == 0 else ""
            s.append(f'<p{klasse}><b>{wann}:</b> {e(p["name"])}{alter}</p>')
    s.append("</section>")
    k.append("".join(s))

    # 3 Heute ist …
    t = (a or {}).get("tag_des")
    h3 = ['<section class="kasten"><h3>Heute ist …</h3>']
    if t:
        h3.append(f'<p><b>{e(t["titel"])}</b></p><p>{e(t["text"])}</p>')
        if t.get("quelle"):
            h3.append(f'<p class="quelle">{e(t["quelle"])}</p>')
    else:
        h3.append(f'<p><b>{WOCHENTAGE[dt.date.fromisoformat(f["datum"]).weekday()]}</b> – einfach ein guter Tag.</p>')
    h3.append("</section>")
    k.append("".join(h3))

    # 4 Heute vor … / Wort des Tages / Kurios – schreibt die Redaktion (Feld "spalte4").
    # Kein automatischer Wikipedia-Ausschnitt mehr (Rückmeldung 2.12.2026: abgeschnittene,
    # belanglose Einträge). Ohne "spalte4" entfällt die Spalte, der Kasten hat dann drei Spalten.
    s4 = (a or {}).get("spalte4")
    if s4 and s4.get("text"):
        h = [f'<section class="kasten"><h3>{e(s4.get("kopf") or "Heute vor …")}</h3>']
        if s4.get("titel"):
            h.append(f'<p><b>{e(s4["titel"])}</b></p>')
        h.append(f'<p>{e(s4["text"])}</p>')
        if s4.get("quelle"):
            h.append(f'<p class="quelle">{e(s4["quelle"])}</p>')
        h.append("</section>")
        k.append("".join(h))
    klasse = "tageskasten" if len(k) == 4 else "tageskasten drei"
    return f'<div class="{klasse}">' + "\n".join(k) + "</div>"


SCHRIFTEN = [  # (Familie, Datei, Gewicht, Stil) – alle OFL, liegen in vorlage/fonts
    ("Fraktur", "GrenzeGotisch-700.woff2", 700, "normal"),
    ("Playfair", "Playfair-700.woff2", 700, "normal"),
    ("Playfair", "Playfair-700i.woff2", 700, "italic"),
    ("Source Serif", "SourceSerif-400.woff2", 400, "normal"),
    ("Source Serif", "SourceSerif-400i.woff2", 400, "italic"),
    ("Source Serif", "SourceSerif-600.woff2", 600, "normal"),
    ("Source Serif", "SourceSerif-700.woff2", 700, "normal"),
]


def schriften_css():
    teile = []
    for familie, datei, gewicht, stil in SCHRIFTEN:
        pfad = ROOT / "vorlage" / "fonts" / datei
        if pfad.exists():
            teile.append(f"@font-face {{ font-family: '{familie}'; font-weight: {gewicht}; font-style: {stil}; "
                         f"src: url(data:font/woff2;base64,{base64.b64encode(pfad.read_bytes()).decode()}) format('woff2'); }}")
    return "\n".join(teile)


def rubrik_html(r, etikett, typ):
    q = f'<p class="quelle">Quelle: {e(r["quelle"])}</p>' if r.get("quelle") else ""
    inhalt = (f'<p class="ressort">{etikett}</p><h2>{e(r["titel"])}</h2>'
              f'<div class="text"><p>{trenne(e(r["text"]))}</p></div>{q}')
    return block(typ, inhalt, r.get("breite"), r["titel"])


def termine_html(t):
    zeilen = "".join(
        f'<li><b>{e(x["was"])}</b>'
        + (("<br>" + " · ".join(e(x[k]) for k in ("wann", "wo", "info") if x.get(k)))
           if any(x.get(k) for k in ("wann", "wo", "info")) else "")
        + (f' <span class="quelle">({e(x["quelle"])})</span>' if x.get("quelle") else "")
        + "</li>"
        for x in t["eintraege"])
    titel = t.get("titel", "Oslo erleben")
    return block("termine", f'<p class="ressort">{e(titel)}</p><ul class="text">{zeilen}</ul>',
                 t.get("breite"), titel)


def spekulation_html(sp):
    inhalt = ('<div class="kasten-grau"><p class="ressort">Jenseits des Messbaren</p>'
              f'<h2>{e(sp["titel"])}</h2><div class="text">{trenne(sp["text_html"])}'
              f'</div>{quellen_html(sp.get("quellen"))}</div>')
    return block("spekulation", inhalt, sp.get("breite"), sp["titel"])


def spruch_band(z):
    """Spruch des Tages auf Seite 1: schmales Band zwischen Kopf und Tageskasten."""
    return (f'<div class="spruch"><span class="spruchtext">„{e(z["text"])}“</span>'
            f'<span class="spruchautor">{e(z.get("autor", ""))}</span></div>')


def zitat_html(z):
    """Zitat als gestalterischer Bruch: quer über die Seite (Breite 3) groß und mittig,
    schmal (Breite 1) als hohe Zitatsäule."""
    inhalt = (f'<blockquote><p class="zitattext">„{e(z["text"])}“</p>'
              f'<footer>{e(z.get("autor", ""))}</footer></blockquote>')
    return block("zitat", inhalt, z.get("breite"), "Zitat")


def kurz_html(k, etikett="Kurz notiert", typ="kurz"):
    zeilen = "".join(
        f'<li>{"<b>" + e(x["titel"]) + "</b> " if x.get("titel") else ""}{trenne(e(x["text"]))}'
        + (f' <span class="quelle">({e(x["quelle"])})</span>' if x.get("quelle") else "") + "</li>"
        for x in k["meldungen"])
    hinweis = f'<p class="klein offenlegung">{e(k["hinweis"])}</p>' if k.get("hinweis") else ""
    return block(typ, f'<p class="ressort">{e(k.get("titel") or etikett)}</p><ul class="text">{zeilen}</ul>{hinweis}',
                 k.get("breite"), k.get("titel") or etikett)


def natur_html(n):
    inhalt = (f'<p class="ressort">{e(n.get("rubrik") or "Natur vor der Tür")}</p><h2>{e(n["titel"])}</h2>'
              f'<div class="text">{trenne(n["text_html"])}</div>{quellen_html(n.get("quellen"))}')
    return block("natur", inhalt, n.get("breite"), n["titel"])


def quiz_html(q, gestern):
    teile = ['<div class="quizkasten"><p class="ressort">Quiz</p>']
    if gestern and gestern.get("antwort"):
        teile.append(f'<p class="klein"><b>Auflösung von gestern:</b> {e(gestern["antwort"])}</p>')
    teile.append(f'<p class="quizfrage">{e(q["frage"])}</p>')
    if q.get("optionen"):
        teile.append("<p>" + " &nbsp; ".join(f"<b>{chr(65 + i)}</b> {e(o)}" for i, o in enumerate(q["optionen"])) + "</p>")
    teile.append('<p class="klein">Auflösung morgen.</p></div>')
    return block("quiz", "".join(teile), q.get("breite"), "Quiz")


RICHTUNGEN = [(0, 1), (1, 0), (1, 1), (-1, 1),      # rechts, runter, schräg runter, schräg hoch
              (0, -1), (-1, 0), (-1, -1), (1, -1)]  # rückwärts
GERADE = {(0, 1), (1, 0)}
SCHRAEG = {(1, 1), (-1, 1)}
SCHRAEG_RUECK = {(-1, -1), (1, -1)}
GERADE_RUECK = {(0, -1), (-1, 0)}


def gitter_wort(w):
    """Schreibweise im Gitter: Großbuchstaben, Ä→AE, Ö→OE, Ü→UE, ß→SS, ohne Bindestrich/Leerzeichen."""
    w = w.upper().replace("Ä", "AE").replace("Ö", "OE").replace("Ü", "UE").replace("ß", "SS").replace("ẞ", "SS")
    return re.sub(r"[^A-ZÆØÅ]", "", w)


def buchstabengitter(woerter, saat, groesse=12, rueckwaerts=None):
    """Legt die Wörter (deterministisch je Datum) in ein quadratisches Gitter.

    19.12.2026 (Frauke: „spannender, gern schräg“): Jedes Wort bekommt vorab eine Art –
    gut 40 % schräg, rund 30 % rückwärts (davon die Hälfte schräg rückwärts), der Rest
    gerade. Wörter kreuzen sich bevorzugt. Füllbuchstaben stammen zur Hälfte aus den
    gesuchten Wörtern, damit es mehr falsche Fährten gibt. Gibt (gitter, gelegte Wörter) zurück."""
    import random
    n = len(woerter)
    n_rueck = max(2, round(n * 0.3)) if rueckwaerts is None else rueckwaerts
    n_schraeg = max(2, round(n * 0.4))
    arten = ["schraeg_rueck"] * (n_rueck // 2 + n_rueck % 2) + ["gerade_rueck"] * (n_rueck // 2) + ["schraeg"] * n_schraeg
    arten = (arten + ["gerade"] * n)[:n]
    wahl = {"gerade": GERADE, "schraeg": SCHRAEG, "schraeg_rueck": SCHRAEG_RUECK, "gerade_rueck": GERADE_RUECK}
    haeufig = "EEEEEEENNNNNIIIIISSSSRRRRAAAAATTTTDDDHHHUUULLLCCGGMMOOBBWFKZPVJYXQ"
    eigene = "".join(gitter_wort(w) for w in woerter)
    for g in range(max(groesse, max(len(gitter_wort(w)) for w in woerter)), 17):
        for versuch in range(80):
            rnd = random.Random(f"{saat}-{g}-{versuch}")
            netz = [[None] * g for _ in range(g)]
            gelegt = []
            reihen = arten[:]
            rnd.shuffle(reihen)
            for wort, art in zip(sorted(woerter, key=lambda w: -len(gitter_wort(w))), reihen):
                gw = gitter_wort(wort)
                optionen = []
                for dz, ds in RICHTUNGEN:
                    for z in range(g):
                        for sp in range(g):
                            ez, es = z + dz * (len(gw) - 1), sp + ds * (len(gw) - 1)
                            if not (0 <= ez < g and 0 <= es < g):
                                continue
                            zellen = [(z + dz * i, sp + ds * i) for i in range(len(gw))]
                            if all(netz[a][b] in (None, gw[i]) for i, (a, b) in enumerate(zellen)):
                                kreuz = sum(netz[a][b] is not None for a, b in zellen)
                                if kreuz < len(gw):  # nie ganz in einem anderen Wort verstecken
                                    optionen.append(((dz, ds), zellen, kreuz))
                passend = [o for o in optionen if o[0] in wahl[art]]
                # Ersatz: lieber irgendeine schräge/rückwärts-Lage als gerade
                pool = passend or [o for o in optionen if o[0] not in GERADE] or optionen
                if not pool:
                    break
                beste = max(o[2] for o in pool)
                if beste and rnd.random() < 0.6:
                    pool = [o for o in pool if o[2] == beste]
                _, zellen, _ = rnd.choice(pool)
                for i, (a, b) in enumerate(zellen):
                    netz[a][b] = gw[i]
                gelegt.append(wort)
            else:
                for zeile in netz:
                    for i, x in enumerate(zeile):
                        if x is None:
                            zeile[i] = rnd.choice(eigene if rnd.random() < 0.5 else haeufig)
                return netz, gelegt
    raise ValueError("Buchstabengitter: Wörter passen nicht ins Gitter – weniger oder kürzere Wörter wählen")


def raetsel_html(r, d):
    """Rätsel ohne Auflösung am nächsten Tag (Rückmeldung 3.12.2026). Art: Buchstabengitter."""
    netz, gelegt = buchstabengitter(r["woerter"], d.isoformat(), r.get("groesse", 12))
    zeilen = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in z) + "</tr>" for z in netz)
    liste = " · ".join(e(w) for w in sorted(gelegt, key=str.lower))
    teile = [f'<div class="quizkasten raetsel"><p class="ressort">{e(r.get("titel") or "Buchstabengitter")}</p>']
    if r.get("text"):
        teile.append(f'<p class="klein">{e(r["text"])}</p>')
    teile.append(f'<table class="gitter">{zeilen}</table>')
    teile.append(f'<p class="woerter">{liste}</p>')
    teile.append('<p class="klein">Waagerecht, senkrecht, oft schräg – manche rückwärts. Ä/Ö/Ü stehen als AE/OE/UE.</p>')
    if r.get("loesungshinweis"):
        teile.append(f'<p class="klein">{e(r["loesungshinweis"])}</p>')
    teile.append("</div>")
    return block("quiz", "".join(teile), r.get("breite"), "Rätsel")


# Der Kurs der Lernecke (chronologisch). Der Zeitstrahl über jeder Folge zeigt, wo man gerade steht.
KUNSTKURS = ["Höhlenmalerei", "Antike", "Mittelalter/Gotik", "Renaissance", "Barock", "Romantik",
             "Realismus", "Impressionismus", "Expressionismus", "Moderne", "Gegenwart"]


def lernecke_html(l):
    """Lernecke Kunstgeschichte (sonntags, seit 7.12.2026): eine Epoche pro Folge, ein typisches Werk als Beispiel.
    20.12.2026 (Frauke): Epoche stand nirgends, Bild mitten auf der Seite mit viel Leere daneben.
    Jetzt: Zeitstrahl über dem Titel, Steckbrief der Epoche am Anfang des Textes, das Bild links, der Text fließt daneben."""
    bild = ""
    b = l.get("bild") or {}
    if b.get("url"):
        try:
            import urllib.request
            req = urllib.request.Request(b["url"], headers={"User-Agent": F.UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                typ = r.headers.get_content_type() or "image/jpeg"
                daten = r.read()
            if typ.startswith("image/") and len(daten) < 8_000_000:
                bild = (f'<figure class="werk"><img src="data:{typ};base64,{base64.b64encode(daten).decode()}" alt="">'
                        f'<figcaption>{e(b.get("nachweis", ""))}</figcaption></figure>')
        except Exception as ex:  # noqa: BLE001
            print(f"Lernecke-Bild nicht geladen: {ex}", file=sys.stderr)
    ep = l.get("epoche") or {}
    kopf = "Lernecke Kunstgeschichte" + (f" · Folge {l['folge']}" if l.get("folge") else "")
    inhalt = f'<p class="ressort">{e(kopf)}</p>'
    if ep.get("name"):
        teile = []
        for name in KUNSTKURS:
            if name.lower() in ep["name"].lower() or ep["name"].lower() in name.lower():
                teile.append(f"<b>{e(name)}</b>")
            else:
                teile.append(e(name))
        inhalt += f'<p class="zeitstrahl">{" → ".join(teile)}</p>'
    inhalt += f'<h2>{e(l["titel"])}</h2>'
    if l.get("unterzeile"):
        inhalt += f'<p class="unterzeile">{e(l["unterzeile"])}</p>'
    steckbrief = ""
    if ep.get("name"):
        zeilen = [f'<p class="ressort">Steckbrief: {e(ep["name"])}</p>']
        if ep.get("zeit"):
            zeilen.append(f'<p><b>Wann:</b> {e(ep["zeit"])}</p>')
        if ep.get("ort"):
            zeilen.append(f'<p><b>Wo:</b> {e(ep["ort"])}</p>')
        if l.get("merkmale"):
            zeilen.append("<p><b>Typisch:</b></p><ul>" + "".join(f"<li>{e(m)}</li>" for m in l["merkmale"]) + "</ul>")
        steckbrief = f'<aside class="steckbrief">{"".join(zeilen)}</aside>'
    text = f'<div class="text">{steckbrief}{trenne(l["text_html"])}</div>'
    if bild:
        inhalt += f'<div class="lern-koerper"><div class="lern-links">{bild}</div>{text}</div>'
    else:
        inhalt += text
    inhalt += quellen_html(l.get("quellen"))
    return block("lernecke", inhalt, l.get("breite") or 3, l["titel"])


def sudoku(saat, leer_ziel=50):
    """Sudoku mit eindeutiger Lösung, je Datum fest (gleiche Ausgabe = gleiches Rätsel).
    Gibt (rätsel, lösung) als 9×9-Listen zurück, 0 = leeres Feld. leer_ziel 50 ≈ mittelschwer."""
    import random
    rnd = random.Random(saat)

    def moeglich(g, i, z):
        r, c = divmod(i, 9)
        if any(g[r * 9 + k] == z for k in range(9)) or any(g[k * 9 + c] == z for k in range(9)):
            return False
        br, bc = r // 3 * 3, c // 3 * 3
        return all(g[(br + y) * 9 + bc + x] != z for y in range(3) for x in range(3))

    def fuellen(g):
        try:
            i = g.index(0)
        except ValueError:
            return True
        for z in rnd.sample(range(1, 10), 9):
            if moeglich(g, i, z):
                g[i] = z
                if fuellen(g):
                    return True
                g[i] = 0
        return False

    def zaehle(g, grenze=2):
        try:
            i = g.index(0)
        except ValueError:
            return 1
        n = 0
        for z in range(1, 10):
            if moeglich(g, i, z):
                g[i] = z
                n += zaehle(g, grenze)
                g[i] = 0
                if n >= grenze:
                    break
        return n

    loesung = [0] * 81
    fuellen(loesung)
    raetsel = loesung[:]
    leer = 0
    for i in rnd.sample(range(81), 81):
        if leer >= leer_ziel:
            break
        alt, raetsel[i] = raetsel[i], 0
        if zaehle(raetsel[:]) != 1:
            raetsel[i] = alt
        else:
            leer += 1
    return [raetsel[r * 9:r * 9 + 9] for r in range(9)], [loesung[r * 9:r * 9 + 9] for r in range(9)]


def sudoku_html(d, cfg=None):
    """Sudoku (am Wochenende automatisch, seit 20.12.2026: „gerade am WE ist aktivierende Unterhaltung wichtig“).
    Auflösung klein und kopfüber im selben Kasten – nichts wartet bis morgen."""
    cfg = cfg if isinstance(cfg, dict) else {}
    leer = {"leicht": 44, "mittel": 50, "schwer": 55}.get(cfg.get("stufe", "mittel"), 50)
    r, l = sudoku("sudoku-" + d.isoformat(), leer)

    def tabelle(g, klasse):
        return f'<table class="{klasse}">' + "".join(
            "<tr>" + "".join(f"<td>{z or ''}</td>" for z in zeile) + "</tr>" for zeile in g) + "</table>"
    inhalt = (f'<div class="quizkasten sudoku-kasten"><p class="ressort">Sudoku · {e(cfg.get("stufe", "mittel"))}</p>'
              f'<p class="klein">Jede Zeile, jede Spalte und jedes Neunerfeld enthält die Ziffern 1 bis 9 genau einmal.</p>'
              f'{tabelle(r, "sudoku")}'
              f'<div class="kopfueber"><p class="klein">Auflösung</p>{tabelle(l, "sudoku klein")}</div></div>')
    return block("quiz", inhalt, cfg.get("breite") or 1, "Sudoku")


def wochenquiz_html(q):
    """Quiz mit Auflösung kopfüber im selben Kasten (Frauke 20.12.2026: Quiz fehlt, aber keine Auflösung erst
    am nächsten Tag – Rückmeldung 3.12.). Feld "wochenquiz": {"titel", "fragen": [{"frage", "antworten": [..],
    "richtig": Index, "erklaerung"}]}."""
    teile = [f'<div class="quizkasten wochenquiz"><p class="ressort">{e(q.get("titel") or "Wochenend-Quiz")}</p>']
    if q.get("text"):
        teile.append(f'<p class="klein">{e(q["text"])}</p>')
    loes = []
    teile.append('<ol class="fragen">')
    for n, f_ in enumerate(q["fragen"], 1):
        bst = "abcdef"
        antw = " ".join(f"<span>{bst[i]}) {e(x)}</span>" for i, x in enumerate(f_.get("antworten") or []))
        teile.append(f'<li><b>{e(f_["frage"])}</b>' + (f'<br>{antw}' if antw else "") + "</li>")
        richtig = f_.get("richtig")
        if isinstance(richtig, int) and f_.get("antworten"):
            r_txt = f'{bst[richtig]}) {e(f_["antworten"][richtig])}'
        else:
            r_txt = e(str(f_.get("loesung", "")))
        loes.append(f'<b>{n}</b> {r_txt}' + (f' – {e(f_["erklaerung"])}' if f_.get("erklaerung") else ""))
    teile.append("</ol>")
    teile.append(f'<div class="kopfueber"><p class="klein"><b>Auflösung:</b> {" · ".join(loes)}</p></div></div>')
    return block("quiz", "".join(teile), q.get("breite"), q.get("titel") or "Wochenend-Quiz")


def panel_spalten(bild, anzahl=3):
    """Misst im Comic-Bild, wo die Panels links und rechts anfangen (Anteile der Bildbreite) –
    damit die Bildtexte genau unter ihren Panels stehen (Rückmeldung 10.12.2026: Texte verrutscht).
    Gibt [(von, bis), …] oder None, wenn die Panels nicht sauber zu finden sind."""
    try:
        from PIL import Image
        im = Image.open(bild).convert("L")
        im.thumbnail((800, 800))
        w, h = im.size
        px = im.load()
        voll = [sum(1 for y in range(h) if px[x, y] < 200) / h > 0.02 for x in range(w)]
        teile, start = [], None
        for x, v in enumerate(voll + [False]):
            if v and start is None:
                start = x
            elif not v and start is not None:
                if x - start > w * 0.1:
                    teile.append((start / w, x / w))
                start = None
        return teile if len(teile) == anzahl else None
    except Exception:  # noqa: BLE001
        return None


def comic_html(d, c):
    bild = ROOT / "druck" / f"{d.isoformat()}-comic.jpg"
    panels = c.get("panels", [])
    spalten = panel_spalten(bild, len(panels)) if bild.exists() and len(panels) > 1 else None
    if spalten:
        # Raster: Rand · Panel 1 · Lücke · Panel 2 · Lücke · Panel 3 · Rand – in Prozent der Bildbreite
        breiten, pos = [], 0.0
        for von, bis in spalten:
            breiten += [von - pos, bis - von]
            pos = bis
        breiten.append(1 - pos)
        raster = " ".join(f"{max(b, 0) * 100:.2f}%" for b in breiten)
        texte = "".join(f'<p style="grid-column:{2 * i + 2}">{e(p.get("text", ""))}</p>' for i, p in enumerate(panels))
        stil = f' style="grid-template-columns:{raster}; column-gap:0"'
    else:
        texte = "".join(f'<p>{e(p.get("text", ""))}</p>' for p in panels)
        stil = f' style="grid-template-columns:repeat({max(len(panels), 1)}, 1fr)"'
    if bild.exists():
        inhalt = f'<img src="{bild.name}" alt="">'
    elif c.get("svg"):
        inhalt = c["svg"]
    else:
        inhalt = '<div class="comic-leer">[ Hier erscheint beim Druck der gezeichnete Comic ]</div>'
    klasse = "comic einzelbild" if len(panels) == 1 else "comic"
    return (f'<section class="{klasse}"><h3>{e(c.get("titel", "Frau Früh"))}</h3>'
            f'<div class="comic-rahmen">{inhalt}<div class="comic-unter"><div class="comic-texte"{stil}>{texte}</div></div></div></section>')

def baue_html(d, f, a):
    """Seitenraster aus Blöcken (Breite in Dritteln, Feld "breite": 1–3).
    Seite 1: Tageskasten, Aufmacher (quer, 3), Artikel ohne "seite": 2, Gute Nachricht.
    Seite 2: Artikel mit "seite": 2, Jenseits des Messbaren, Natur vor der Tür, Oslo erleben, Zitat (nur mit "seite": 2 – sonst Spruch-Band auf Seite 1),
    Kurz notiert, Quiz, Notiz, Comic unten.
    Reihenfolge innerhalb der Seite = Reihenfolge im JSON; Lücken werden automatisch aufgefüllt."""
    css = schriften_css() + "\n" + (ROOT / "vorlage" / "zeitung.css").read_text(encoding="utf-8")
    a = a or {}
    nr = a.get("ausgabe_nr")
    kopf = (f'<header class="kopf"><div class="titelzeile">'
            f'<span class="links">{e(datum_lang(d))}</span>'
            f'<h1>Fraukes Frühkurier</h1>'
            f'<span class="rechts">{"Nr. " + str(nr) + " · " if nr else ""}Ammerud · Oslo</span></div></header>')
    kopf2 = (f'<header class="kopf-klein"><span>{e(datum_lang(d))}</span>'
             f'<span class="titel">Fraukes Frühkurier</span><span>Seite 2</span></header>')

    artikel = a.get("artikel", [])
    s1, s2 = [], []
    if a.get("aufmacher"):
        s1.append(artikel_html(a["aufmacher"], "aufmacher"))
    s1 += [artikel_html(x) for x in artikel if x.get("seite") != 2]
    if a.get("ki_kompakt") and a["ki_kompakt"].get("meldungen"):  # seit 5.12.2026: KI-Nachrichten auf Seite 1
        s1.append(kurz_html(a["ki_kompakt"], "KI kompakt", "ki_kompakt"))
    if a.get("gute_nachricht"):
        s1.append(rubrik_html(a["gute_nachricht"], "Gute Nachricht des Tages", "gute_nachricht"))
    if not a:
        s1.append(block("artikel", '<p class="notiz">Die Redaktion hat heute verschlafen – hier nur der '
                                   "Tageskasten. Morgen wieder mit Artikeln.</p>", 3))

    s2 += [artikel_html(x) for x in artikel if x.get("seite") == 2]
    if a.get("lernecke"):
        s2.append(lernecke_html(a["lernecke"]))
    if a.get("spekulation"):
        s2.append(spekulation_html(a["spekulation"]))
    if a.get("natur"):
        s2.append(natur_html(a["natur"]))
    if a.get("termine") and a["termine"].get("eintraege"):
        s2.append(termine_html(a["termine"]))
    if a.get("zitat") and a["zitat"].get("seite") == 2:  # Standard: Spruch-Band auf Seite 1
        s2.append(zitat_html(a["zitat"]))
    if a.get("kurz") and a["kurz"].get("meldungen"):
        s2.append(kurz_html(a["kurz"]))
    if a.get("politiloggen") and a["politiloggen"].get("meldungen"):  # seit 5.12.2026
        s2.append(kurz_html(a["politiloggen"], "Polizei kurios – die Woche", "kurz"))
    if a.get("wochenquiz") and a["wochenquiz"].get("fragen"):
        s2.append(wochenquiz_html(a["wochenquiz"]))
    if a.get("raetsel"):
        s2.append(raetsel_html(a["raetsel"], d))
    elif a.get("quiz"):  # alte Form (bis 3.12.2026)
        vortag = ROOT / "ausgabe" / f"{(d - dt.timedelta(days=1)).isoformat()}.json"
        gestern = json.loads(vortag.read_text(encoding="utf-8")).get("quiz") if vortag.exists() else None
        s2.append(quiz_html(a["quiz"], gestern))
    # Sudoku: am Wochenende automatisch (abschalten mit "sudoku": false), sonst nur mit "sudoku": {...}
    if a and (a.get("sudoku") or (d.weekday() >= 5 and a.get("sudoku") is not False)):
        s2.append(sudoku_html(d, a.get("sudoku")))
    if a.get("notiz"):
        s2.append(block("artikel", f'<p class="notiz">{e(a["notiz"])}</p>', 3, "Notiz"))

    spruch = spruch_band(a["zitat"]) if a.get("zitat") and a["zitat"].get("seite") != 2 else ""
    comic = comic_html(d, a["comic"]) if a.get("comic") else ""
    fehler = f'<p class="technik">Technik: {e("; ".join(f["fehler"]))[:300]}</p>' if f.get("fehler") else ""
    seite2 = ""
    if s2 or comic:
        seite2 = (f'<section class="seite">{kopf2}<main class="raster">{chr(10).join(s2)}</main>'
                  f'{comic}{fehler}</section>')
        fehler = ""
    return f"""<!doctype html>
<html lang="de"><head><meta charset="utf-8"><title>Fraukes Frühkurier {d.isoformat()}</title>
<style>{css}</style></head>
<body>
<section class="seite">{kopf}{spruch}{tageskasten(f, a)}<main class="raster">{chr(10).join(s1)}</main>{fehler}</section>
{seite2}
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
