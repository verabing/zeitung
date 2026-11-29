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

    ziel = ROOT / "lage" / "heute.json"
    ziel.parent.mkdir(exist_ok=True)
    ziel.write_text(json.dumps({
        "erstellt": jetzt.isoformat(timespec="minutes"),
        "zeitraum_stunden": a.stunden,
        "anzahl": len(meldungen),
        "fehler": fehler,
        "meldungen": meldungen,
    }, ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"{len(meldungen)} Meldungen, {len(fehler)} Feeds mit Fehler -> {ziel}")
    for f in fehler:
        print("  !", f)


if __name__ == "__main__":
    main()
