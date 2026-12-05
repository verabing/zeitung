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

    ziel = ROOT / "lage" / "heute.json"
    ziel.parent.mkdir(exist_ok=True)
    ziel.write_text(json.dumps({
        "erstellt": jetzt.isoformat(timespec="minutes"),
        "zeitraum_stunden": a.stunden,
        "anzahl": len(meldungen),
        "fehler": fehler,
        "meldungen": meldungen,
        "politiloggen": pl,
    }, ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"{len(meldungen)} Meldungen, {len(pl)} aus dem Politiloggen, {len(fehler)} Feeds mit Fehler -> {ziel}")
    for f in fehler:
        print("  !", f)


if __name__ == "__main__":
    main()
