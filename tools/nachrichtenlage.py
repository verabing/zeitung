#!/usr/bin/env python3
"""Nachrichtenlage ohne KI: holt die Feeds aus profil/quellen.yaml und schreibt
lage/heute.json – nur Überschrift, ein Satz, Datum, Link, Quelle; letzte 36 Stunden.

    python tools/nachrichtenlage.py [--stunden 36] [--max-pro-feed 12]
"""
import argparse
import datetime as dt
import email.utils
import html
import json
import re
import time
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
UA = "Mozilla/5.0 (compatible; frauke-fruehkurier/1.0; +https://github.com/verabing/zeitung)"


def text(el):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", el or ""))).strip() if el else ""


def datum(s):
    if not s:
        return None
    s = s.strip()
    try:
        d = email.utils.parsedate_to_datetime(s)
    except (TypeError, ValueError):
        try:
            d = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
        except ValueError:
            return None
    return d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)


def lokal(tag):
    return tag.rsplit("}", 1)[-1]


def eintraege(xml_bytes):
    root = ET.fromstring(xml_bytes)
    for el in root.iter():
        if lokal(el.tag) not in ("item", "entry"):
            continue
        felder = {}
        for kind in el:
            name = lokal(kind.tag)
            if name == "link":
                href = kind.get("href")
                if href and kind.get("rel", "alternate") == "alternate":
                    felder.setdefault("link", href)
                elif kind.text and kind.text.strip():
                    felder.setdefault("link", kind.text.strip())
            elif name in ("title", "description", "summary", "pubDate", "published", "updated", "date"):
                felder.setdefault(name, "".join(kind.itertext()))
        yield {
            "titel": text(felder.get("title")),
            "satz": text(felder.get("description") or felder.get("summary"))[:240],
            "zeit": datum(felder.get("pubDate") or felder.get("published") or felder.get("date") or felder.get("updated")),
            "link": felder.get("link", ""),
        }


def hole(feed, seit, max_n, ausschluss):
    req = urllib.request.Request(feed["url"], headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=25) as r:
        daten = r.read()
    out = []
    for e in eintraege(daten):
        if not e["titel"] or (e["zeit"] and e["zeit"] < seit):
            continue
        such = f" {e['titel']} {e['satz']} ".lower()
        if any(w in such for w in ausschluss):
            continue
        out.append({
            "quelle": feed["name"], "ressort": feed.get("ressort", ""),
            "zeit": e["zeit"].astimezone(dt.timezone.utc).isoformat(timespec="minutes") if e["zeit"] else None,
            "titel": e["titel"], "satz": e["satz"], "link": e["link"],
        })
        if len(out) >= max_n:
            break
    return out


# ---------------------------------------------------------------- Politiloggen
# Einsatzmeldungen der Polizei (politiet.no/politiloggen) – Rohstoff für die Rubrik „Aus dem Politiloggen“
# (Rückmeldung 5.12.2026: „die dümmsten Neuigkeiten des Tages“, Oslo oder Norwegen).
# Gewalt, Vermisste, Unfälle mit Verletzten, Brände usw. werden hier schon aussortiert.
PL_API = "https://www.politiet.no/politiloggen/api/messagethreads"
PL_OSLO = 201
PL_KATEGORIEN = {"Dyr", "Ro og orden", "Andre hendelser", "Trafikk", "Arrangement", "Skadeverk", "Tyveri", "Vær"}
PL_TABU = ["kniv", "våpen", "pistol", "skyt", "vold", "slått", "slo ", "slag", "slåss", "sloss", "sparket", "spytt", "skadd",
           "skade", "død", "omkom", "livløs", "ambulanse", "sykehus", "legevakt", "helsevesen", "voldtekt", "seksuel",
           "trussel", "truet", "trusler", "narkotika", "ranet", "ransforsøk", "brann", "savnet", "selvmord", "barn", "kontaktforbud",
           "nødetat", "kollisjon", "kjørt i hverandre", "påkjør", "veltet", "promille", "ruskjøring"]


def politiloggen(stunden):
    seit = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=stunden)
    trads = {}
    for extra in ("", f"&districtIds={PL_OSLO}"):
        for skip in range(0, 600, 50):
            url = f"{PL_API}?skip={skip}&take=50&sortByEnum=LastMessageOn&timeSpanType=LastQuarter{extra}"
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=30) as r:
                d = json.load(r)
            liste = d.get("messageThreads", [])
            for t in liste:
                trads[t["id"]] = t
            if not d.get("hasMoreResults") or not liste or datum(liste[-1]["lastMessageOn"]) < seit:
                break
    out = []
    for t in trads.values():
        zeit = datum(t["createdOn"])
        if zeit < seit or t.get("category") not in PL_KATEGORIEN:
            continue
        text_ = " / ".join(re.sub(r"\s+", " ", m.get("text") or "").strip() for m in t.get("messages", []))
        if any(w in f" {text_.lower()} " for w in PL_TABU):
            continue
        out.append({
            "oslo": t.get("districtId") == PL_OSLO,
            "distrikt": t.get("district"), "kategorie": t.get("category"),
            "ort": ", ".join(x for x in (t.get("municipality"), t.get("area")) if x),
            "zeit": zeit.isoformat(timespec="minutes"), "text": text_[:600],
            "link": f"https://www.politiet.no/politiloggen/hendelse/{t['id']}",
        })
    out.sort(key=lambda x: (not x["oslo"], x["zeit"]))
    return out


# ---------------------------------------------------------------- Blaulicht Deutschland
# Polizei-Pressemeldungen aus ganz Deutschland (presseportal.de/blaulicht, ~500–1500 am Tag, 30 je Seite).
# Nur Überschrift + Anriss; ein Wortfilter fischt Skurriles heraus (Tiere, Kurioses, Weihnachtliches …)
# und wirft Gewalt, Unfälle, Rausch usw. weg. Die Redaktion öffnet die gewählten Meldungen selbst.
BL_STAMM = ["kurios", "skurril", "ungewöhnlich", "alltäglich", "tierisch", "ausgebüxt", "entlaufen", "entflogen",
            "auf abwegen", "ausreißer", "waschbär", "eichhörnchen", "wildschwein", "känguru", "papagei", "wellensittich",
            "schildkröte", "alpaka", "weihnachtsbaum", "weihnachtsmann", "nikolaus", "rentier", "lebkuchen",
            "schneemann", "osterhase", "rasenmäher", "aufsitzmäher", "bobbycar", "einkaufswagen", "saugroboter",
            "schafbock", "ziegenbock", "maultier", "feststeck", "steckte fest", "eingeklemmt", "verirrt", "seltsam",
            "merkwürdig", "ausrede", "kopfschüttel", "badewanne", "toilettensitz"]
BL_WORT = ["ente", "enten", "gans", "gänse", "kuh", "kühe", "rind", "rinder", "schaf", "schafe", "ziege", "ziegen",
           "pferd", "pferde", "pony", "ponys", "esel", "schwein", "schweine", "lama", "lamas", "schwan", "schwäne",
           "fuchs", "dachs", "reh", "biber", "uhu", "eule", "schlange", "python", "echse", "leguan", "hahn", "huhn",
           "hühner", "igel", "hund", "hunde", "katze", "katzen", "kater", "storch", "trecker", "traktor", "roboter", "drohne", "pizza", "döner", "bratwurst"]
BL_TABU = ["tot", "tote", "tödlich", "getötet", "leiche", "verletz", "messer", "waffe", "schuss", "schüss", "raub",
           "überfall", "vergewalt", "sexuell", "kind", "kinder", "missbrauch", "vermisst", "brand", "feuer", "unfall",
           "körperverletzung", "bedroh", "schläger", "angriff", "betrug", "enkeltrick", "rassis", "hakenkreuz",
           "volksverhetz", "suizid", "drogen", "alkohol", "promille", "schlangenlinie", "trunkenheit", "einbruch",
           "eingebrochen", "tierquäl", "misshandel", "erschossen", "eingeschläfert", "verendet"]
BL_GUT = re.compile(r"(?:" + "|".join(map(re.escape, BL_STAMM)) + r")|\b(?:" + "|".join(BL_WORT) + r")\b")
BL_BOES = re.compile(r"\b(?:" + "|".join(map(re.escape, BL_TABU)) + r")")


def blaulicht(stunden, max_n=40):
    seit = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=stunden)
    berlin = dt.timezone(dt.timedelta(hours=1))  # Winterzeit genügt für die Grenze
    out = []
    for off in range(0, 3000, 30):
        url = "https://www.presseportal.de/blaulicht/" + (str(off) if off else "")
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=30) as r:
            seite = r.read().decode("utf-8", "replace")
        arts = re.findall(r'<article class="news".*?</article>', seite, re.S)
        zeit = None
        for a in arts:
            d = re.search(r'class="date">([\d.]+) &ndash; ([\d:]+)', a)
            lk = re.search(r'href="(https://www\.presseportal\.de/blaulicht/pm/[^"]+)"', a)
            tt = re.search(r'title="([^"]*)"><span>', a)
            if not (d and lk and tt):
                continue
            zeit = dt.datetime.strptime(f"{d.group(1)} {d.group(2)}", "%d.%m.%Y %H:%M").replace(tzinfo=berlin)
            if zeit < seit:
                continue
            anriss = re.search(r"</h3>\s*(<p.*?</p>)", a, re.S)
            txt = text(anriss.group(1)) if anriss else ""
            ort = re.search(r'class="news-topic[^>]*>([^<]+)<', a)
            such = f"{html.unescape(tt.group(1))} {txt}".lower()
            treffer = set(BL_GUT.findall(such))
            if not treffer or BL_BOES.search(such):
                continue
            out.append({"zeit": zeit.isoformat(timespec="minutes"), "ort": html.unescape(ort.group(1)) if ort else "",
                        "titel": html.unescape(tt.group(1)), "text": txt[:400], "link": lk.group(1),
                        "treffer": sorted(treffer)})
        if not arts or (zeit and zeit < seit):
            break
        time.sleep(0.5)  # höflich
    out.sort(key=lambda x: -len(x["treffer"]))
    return out[:max_n]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stunden", type=int, default=36)
    ap.add_argument("--max-pro-feed", type=int, default=12)
    a = ap.parse_args()
    cfg = yaml.safe_load((ROOT / "profil" / "quellen.yaml").read_text(encoding="utf-8"))
    ausschluss = [w.lower() for w in cfg.get("ausschluss", [])]
    jetzt = dt.datetime.now(dt.timezone.utc)
    seit = jetzt - dt.timedelta(hours=a.stunden)

    meldungen, fehler, gesehen = [], [], set()

    def job(feed):
        try:
            return feed, hole(feed, seit, a.max_pro_feed, ausschluss), None
        except Exception as exc:  # noqa: BLE001
            return feed, [], f"{feed['name']}: {type(exc).__name__}: {exc}"[:200]

    with ThreadPoolExecutor(max_workers=8) as pool:
        for feed, liste, err in pool.map(job, cfg.get("feeds", [])):
            if err:
                fehler.append(err)
            for m in liste:
                schluessel = re.sub(r"\W+", "", m["titel"].lower())[:80]
                if schluessel not in gesehen:
                    gesehen.add(schluessel)
                    meldungen.append(m)

    try:
        pl = politiloggen(a.stunden)
    except Exception as exc:  # noqa: BLE001
        pl = []
        fehler.append(f"Politiloggen: {type(exc).__name__}: {exc}"[:200])

    try:
        bl = blaulicht(a.stunden)
    except Exception as exc:  # noqa: BLE001
        bl = []
        fehler.append(f"Blaulicht: {type(exc).__name__}: {exc}"[:200])

    ziel = ROOT / "lage" / "heute.json"
    ziel.parent.mkdir(exist_ok=True)
    ziel.write_text(json.dumps({
        "erstellt": jetzt.isoformat(timespec="minutes"),
        "zeitraum_stunden": a.stunden,
        "anzahl": len(meldungen),
        "fehler": fehler,
        "meldungen": meldungen,
        "politiloggen": pl,
        "blaulicht_de": bl,
    }, ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"{len(meldungen)} Meldungen, {len(pl)} aus dem Politiloggen, {len(bl)} Blaulicht DE, {len(fehler)} Feeds mit Fehler -> {ziel}")
    for f in fehler:
        print("  !", f)


if __name__ == "__main__":
    main()
