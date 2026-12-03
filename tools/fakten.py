#!/usr/bin/env python3
"""Feste Tagesdaten ohne KI: Wetter, Störungen, Geburtstage, Heute vor x Jahren.

Jeder Abschnitt ist für sich abgesichert: fällt eine Quelle aus, steht dort
None, und die Zeitung erscheint trotzdem.

    python tools/fakten.py [--datum JJJJ-MM-TT]   -> schreibt JSON nach stdout
"""
import argparse
import datetime as dt
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

ROOT = Path(__file__).resolve().parent.parent
TZ = ZoneInfo("Europe/Oslo")
UA = "verabing-zeitung/1.0 (+https://github.com/verabing/zeitung)"
ENTUR_CLIENT = "verabing-zeitung"


def get_json(url, headers=None, data=None, timeout=20):
    h = {"User-Agent": UA, "Accept": "application/json"}
    h.update(headers or {})
    req = urllib.request.Request(url, headers=h, data=data)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def lade_yaml(name):
    return yaml.safe_load((ROOT / "profil" / name).read_text(encoding="utf-8")) or {}


# ---------------------------------------------------------------- Wetter

SYMBOLE = {
    "clearsky": "klar", "fair": "heiter", "partlycloudy": "teils bewölkt",
    "cloudy": "bewölkt", "fog": "Nebel",
    "lightrain": "leichter Regen", "rain": "Regen", "heavyrain": "starker Regen",
    "lightrainshowers": "leichte Schauer", "rainshowers": "Regenschauer",
    "heavyrainshowers": "kräftige Schauer",
    "lightsleet": "leichter Schneeregen", "sleet": "Schneeregen",
    "heavysleet": "starker Schneeregen", "lightsleetshowers": "Schneeregenschauer",
    "sleetshowers": "Schneeregenschauer", "heavysleetshowers": "Schneeregenschauer",
    "lightsnow": "leichter Schnee", "snow": "Schnee", "heavysnow": "starker Schnee",
    "lightsnowshowers": "Schneeschauer", "snowshowers": "Schneeschauer",
    "heavysnowshowers": "kräftige Schneeschauer",
}


def symbol_text(code):
    if not code:
        return ""
    base = code.split("_")[0]
    gewitter = base.endswith("andthunder")
    base = base.removesuffix("andthunder")
    text = SYMBOLE.get(base, base)
    return text + (" mit Gewitter" if gewitter else "")


def glaette(stunden, heute, von=6, bis=22):
    """Glätte heute zwischen 6 und 22 Uhr? Gibt {"ab", "bis", "grund"} oder None.

    `stunden`: [(datetime, temp, mm)] chronologisch, **inklusive des Vortags** – sonst fehlt
    der Regen von gestern (Rückmeldung 3.12.2026: Regen bis mittags am 2.12., klare Nacht,
    −1 °C am Morgen → glatt in Ammerud, das Blatt schwieg, weil es nur den heutigen Tag sah).
    Glatt heißt:
      - Niederschlag bei höchstens +1 °C (Schnee, Schneeregen, gefrierender Regen) oder
      - Frost (≤ 0 °C), wenn in den 24 Stunden davor ≥ 0,5 mm gefallen sind (überfrierende Nässe).
    Nicht mehr: „irgendwann ≤ 2 °C und irgendwann Regen“ (Fehlalarm bei 8 °C, 2.12.2026).
    Ende: erste Stunde danach mit über +1 °C und ohne Niederschlag bei ≤ 1 °C."""
    ab = grund = ende = None
    for i, (t, temp, mm) in enumerate(stunden):
        if t.date() != heute or not von <= t.hour <= bis:
            continue
        vorher = sum(m for (t2, _, m) in stunden[:i] if (t - t2).total_seconds() <= 24 * 3600)
        if mm > 0.1 and temp <= 1:
            g = "Schnee oder Schneeregen um 0 °C"
        elif temp <= 0 and vorher >= 0.5:
            g = "überfrierende Nässe nach Regen"
        else:
            g = None
        if g and ab is None:
            ab, grund = t.hour, g
        elif ab is not None and not g and ende is None and temp > 1:
            ende = t.hour
        elif g:
            ende = None
    if ab is None:
        return None
    return {"ab": ab, "bis": ende, "grund": grund}


def vortag_stunden(ort, heute):
    """Stunden von gestern 0 Uhr bis jetzt (Temperatur, Niederschlag) von Open-Meteo –
    MET liefert nur Vorhersagen ab der aktuellen Stunde. Fällt die Quelle aus: []."""
    try:
        d = get_json(
            "https://api.open-meteo.com/v1/forecast"
            f"?latitude={ort['lat']:.4f}&longitude={ort['lon']:.4f}"
            "&hourly=temperature_2m,precipitation&past_days=1&forecast_days=1&timezone=Europe%2FOslo"
        )
        h = d["hourly"]
        out = []
        for t, temp, mm in zip(h["time"], h["temperature_2m"], h["precipitation"]):
            t = dt.datetime.fromisoformat(t).replace(tzinfo=TZ)
            if temp is not None and t.date() >= heute - dt.timedelta(days=1):
                out.append((t, temp, mm or 0))
        return out
    except Exception as ex:  # noqa: BLE001
        print(f"Open-Meteo (Vortag): {ex}", file=sys.stderr)
        return []


def wetter_ort(ort, heute):
    d = get_json(
        "https://api.met.no/weatherapi/locationforecast/2.0/compact"
        f"?lat={ort['lat']:.4f}&lon={ort['lon']:.4f}"
    )
    temps, niederschlag, zeiten, stunden = [], 0.0, {}, []
    for ts in d["properties"]["timeseries"]:
        t = dt.datetime.fromisoformat(ts["time"].replace("Z", "+00:00")).astimezone(TZ)
        if t.date() != heute:
            continue
        det = ts["data"]["instant"]["details"]
        temps.append(det["air_temperature"])
        n1 = ts["data"].get("next_1_hours")
        mm = (n1.get("details", {}).get("precipitation_amount", 0) or 0) if n1 else 0
        niederschlag += mm
        stunden.append((t, det["air_temperature"], mm))
        if t.hour in (7, 12, 17):
            nxt = ts["data"].get("next_1_hours") or ts["data"].get("next_6_hours") or {}
            zeiten[f"{t.hour:02d}"] = {
                "temp": round(det["air_temperature"]),
                "wind": round(det.get("wind_speed", 0)),
                "text": symbol_text(nxt.get("summary", {}).get("symbol_code")),
            }
    if not temps:
        return None
    # Vergangenheit (gestern + heute vor der ersten MET-Stunde) davorsetzen
    erste = stunden[0][0]
    stunden = [s for s in vortag_stunden(ort, heute) if s[0] < erste] + stunden
    tmin, tmax = min(temps), max(temps)
    gl = glaette(stunden, heute)
    return {
        "ort": ort["name"],
        "min": round(tmin),
        "max": round(tmax),
        "niederschlag_mm": round(niederschlag, 1),
        "zeiten": zeiten,
        "glaettegefahr": gl is not None,
        "glaette_ab": gl["ab"] if gl else None,
        "glaette_bis": gl["bis"] if gl else None,
        "glaette_grund": gl["grund"] if gl else None,
    }


STUFEN = {"gult": "Gelbe", "oransje": "Orange", "rødt": "Rote"}
EREIGNISSE = {"snø": "Schnee", "is": "Eis", "glatte veier": "Glätte", "vind": "Wind", "kuling": "Sturm",
              "regn": "Starkregen", "styrtregn": "Starkregen", "flom": "Hochwasser", "jordskred": "Erdrutsch",
              "skogbrannfare": "Waldbrandgefahr", "polart lavtrykk": "Polartief", "ising": "Vereisung",
              "snøskred": "Lawinen", "stormflo": "Sturmflut", "torden": "Gewitter"}


def warnung_text(titel):
    """'Snø, gult nivå, Områder rundt Oslofjorden, 2026-11-29T11:00:00+00:00, 2026-11-29T20:00:00+00:00'
    -> 'Gelbe Warnung: Schnee – Områder rundt Oslofjorden, bis 21 Uhr'"""
    teile = [t.strip() for t in titel.split(",")]
    zeiten = []
    rest = []
    for t in teile:
        try:
            zeiten.append(dt.datetime.fromisoformat(t).astimezone(TZ))
        except ValueError:
            rest.append(t)
    if len(rest) < 2:
        return titel
    ereignis = EREIGNISSE.get(rest[0].lower(), rest[0])
    stufe = STUFEN.get(rest[1].split()[0].lower(), "")
    gebiet = ", ".join(rest[2:])
    text = f"{stufe + ' Warnung' if stufe else 'Warnung'}: {ereignis}" + (f" – {gebiet}" if gebiet else "")
    if zeiten:
        ende = max(zeiten)
        heute = dt.datetime.now(TZ).date()
        text += f", bis {ende.hour} Uhr" if ende.date() == heute else f", bis {ende.day}.{ende.month}. {ende.hour} Uhr"
    return text


def warnungen(ort):
    d = get_json(
        "https://api.met.no/weatherapi/metalerts/2.0/current.json"
        f"?lat={ort['lat']:.4f}&lon={ort['lon']:.4f}"
    )
    out = []
    for f in d.get("features", []):
        p = f.get("properties", {})
        titel = p.get("title") or p.get("eventAwarenessName")
        if titel:
            t = warnung_text(titel)
            if t not in out:
                out.append(t)
    return out


# ---------------------------------------------------------------- Sonne (gerechnet, ohne Netz)

def _sonnenzeit(d, lat, lon, aufgang):
    """Sonnenauf-/-untergang (Almanac-Algorithmus, Genauigkeit ~1–2 Min.) als lokale Uhrzeit."""
    import math
    rad, grad = math.radians, math.degrees
    n = d.timetuple().tm_yday
    lng_h = lon / 15
    t = n + ((6 if aufgang else 18) - lng_h) / 24
    m = 0.9856 * t - 3.289
    l = (m + 1.916 * math.sin(rad(m)) + 0.020 * math.sin(rad(2 * m)) + 282.634) % 360
    ra = grad(math.atan(0.91764 * math.tan(rad(l)))) % 360
    ra = (ra + (math.floor(l / 90) * 90 - math.floor(ra / 90) * 90)) / 15
    sin_dec = 0.39782 * math.sin(rad(l))
    cos_dec = math.cos(math.asin(sin_dec))
    cos_h = (math.cos(rad(90.833)) - sin_dec * math.sin(rad(lat))) / (cos_dec * math.cos(rad(lat)))
    if not -1 <= cos_h <= 1:
        return None
    h = (360 - grad(math.acos(cos_h)) if aufgang else grad(math.acos(cos_h))) / 15
    ut = (h + ra - 0.06571 * t - 6.622 - lng_h) % 24
    start = dt.datetime(d.year, d.month, d.day, tzinfo=dt.timezone.utc)
    return (start + dt.timedelta(hours=ut)).astimezone(TZ)


def sonne(heute, lat=59.9133, lon=10.7389):
    def tag(d):
        a, u = _sonnenzeit(d, lat, lon, True), _sonnenzeit(d, lat, lon, False)
        return a, u, round((u - a).total_seconds() / 60) if a and u else None
    a, u, laenge = tag(heute)
    _, _, gestern = tag(heute - dt.timedelta(days=1))
    if not laenge:
        return None
    return {"auf": a.strftime("%H:%M"), "unter": u.strftime("%H:%M"), "laenge_min": laenge,
            "diff_min": laenge - gestern if gestern else None}


# ---------------------------------------------------------------- Entur

SIT_FELDER = "summary { value language } description { value language } validityPeriod { startTime endTime }"


def _text(liste):
    if not liste:
        return ""
    for bevorzugt in ("de", "no", "nob", "nb"):
        for e in liste:
            if e.get("language") == bevorzugt:
                return e["value"]
    return liste[0]["value"]


def stoerungen(cfg):
    teile = []
    for i, l in enumerate(cfg.get("linien", [])):
        teile.append(f'l{i}: line(id: "{l["id"]}") {{ name publicCode situations {{ {SIT_FELDER} }} }}')
    for i, h in enumerate(cfg.get("haltestellen", [])):
        teile.append(f'h{i}: stopPlace(id: "{h["id"]}") {{ name situations {{ {SIT_FELDER} }} }}')
    if not teile:
        return []
    query = "{ " + " ".join(teile) + " }"
    d = get_json(
        "https://api.entur.io/journey-planner/v3/graphql",
        headers={"ET-Client-Name": ENTUR_CLIENT, "Content-Type": "application/json"},
        data=json.dumps({"query": query}).encode(),
    )["data"]
    jetzt = dt.datetime.now(dt.timezone.utc)
    bis = jetzt + dt.timedelta(hours=18)
    out, gesehen = [], set()
    for key, obj in d.items():
        if not obj:
            continue
        wo = obj.get("publicCode") and f"Linie {obj['publicCode']}" or obj.get("name")
        for s in obj.get("situations", []):
            vp = s.get("validityPeriod") or {}
            start = vp.get("startTime") and dt.datetime.fromisoformat(vp["startTime"])
            ende = vp.get("endTime") and dt.datetime.fromisoformat(vp["endTime"])
            if (start and start > bis) or (ende and ende < jetzt):
                continue
            titel = _text(s.get("summary"))
            if titel in gesehen:
                continue
            gesehen.add(titel)
            out.append({"wo": wo, "titel": titel, "text": _text(s.get("description"))})
    return out


# ---------------------------------------------------------------- Geburtstage

def geburtstage(heute, tage_voraus=6):
    leute = lade_yaml("leute.yaml").get("leute", []) or []
    out = []
    for p in leute:
        g = str(p.get("geburtstag", ""))
        teile = g.split("-")
        try:
            if len(teile) == 3:
                jahr, monat, tag = int(teile[0]), int(teile[1]), int(teile[2])
            else:
                jahr, monat, tag = None, int(teile[0]), int(teile[1])
        except (ValueError, IndexError):
            continue
        for delta in range(tage_voraus + 1):
            d = heute + dt.timedelta(days=delta)
            if (d.month, d.day) == (monat, tag):
                out.append({
                    "name": p.get("name"),
                    "beziehung": p.get("beziehung"),
                    "in_tagen": delta,
                    "datum": d.isoformat(),
                    "wird": (d.year - jahr) if jahr else None,
                })
    return sorted(out, key=lambda x: x["in_tagen"])


# ---------------------------------------------------------------- Heute vor x Jahren

TABU_GESCHICHTE = ("krieg", "schlacht", "söldner", "armee", "truppen", "feldzug", "angriff", "bomb",
                   "massaker", "attentat", "ermordet", "hingerichtet", "terror", "putsch", "invasion",
                   "raf", "entführ", "geisel", "anschlag", "mörder", "verbrechen")


def heute_vor(heute, anzahl=3):
    """Ereignisse aus Wikipedia „Was geschah am …“ – ohne Krieg und Gewalt (Redaktionsstatut)."""
    d = get_json(
        "https://de.wikipedia.org/api/rest_v1/feed/onthisday/selected/"
        f"{heute.month:02d}/{heute.day:02d}"
    )
    eintraege = []
    for e in d.get("selected", []):
        jahr = e.get("year")
        if not isinstance(jahr, int) or any(w in e.get("text", "").lower() for w in TABU_GESCHICHTE):
            continue
        vor = heute.year - jahr
        rund = 3 if vor % 100 == 0 else 2 if vor % 50 == 0 else 1 if vor % 25 == 0 or vor % 10 == 0 else 0
        eintraege.append({"jahr": jahr, "vor": vor, "text": e.get("text", ""), "rund": rund})
    # runde Jubiläen zuerst, dann eher jüngere Ereignisse
    eintraege.sort(key=lambda e: (-e["rund"], e["vor"]))
    return [{k: v for k, v in e.items() if k != "rund"} for e in eintraege[:anzahl]]


# ---------------------------------------------------------------- alles

def sicher(name, fn, fehler):
    try:
        return fn()
    except Exception as e:  # noqa: BLE001 – eine Quelle darf nie die Zeitung stoppen
        fehler.append(f"{name}: {type(e).__name__}: {e}")
        return None


def sammle(heute):
    cfg = lade_yaml("pendelweg.yaml")
    fehler = []
    orte = cfg.get("orte", [])
    wetter = [w for w in (sicher(f"wetter {o['name']}", lambda o=o: wetter_ort(o, heute), fehler) for o in orte) if w]
    return {
        "datum": heute.isoformat(),
        "erstellt": dt.datetime.now(TZ).isoformat(timespec="minutes"),
        "wetter": wetter,
        "warnungen": sicher("warnungen", lambda: warnungen(orte[0]), fehler) if orte else [],
        "stoerungen": sicher("entur", lambda: stoerungen(cfg), fehler),
        "geburtstage": sicher("geburtstage", lambda: geburtstage(heute), fehler),
        "heute_vor": sicher("wikipedia", lambda: heute_vor(heute), fehler),
        "sonne": sicher("sonne", lambda: sonne(heute), fehler),
        "fehler": fehler,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--datum", help="JJJJ-MM-TT (Standard: heute in Oslo)")
    a = ap.parse_args()
    heute = dt.date.fromisoformat(a.datum) if a.datum else dt.datetime.now(TZ).date()
    json.dump(sammle(heute), sys.stdout, ensure_ascii=False, indent=2)
    print()


if __name__ == "__main__":
    main()
