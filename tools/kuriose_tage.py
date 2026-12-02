#!/usr/bin/env python3
"""Listet die Einträge von kuriose-feiertage.de für ein Datum (für die Rubrik „Heute ist …“).

    python3 tools/kuriose_tage.py [JJJJ-MM-TT]
"""
import datetime as dt
import html
import re
import sys
import urllib.request

MONATE = ["januar", "februar", "maerz", "april", "mai", "juni", "juli", "august",
          "september", "oktober", "november", "dezember"]
NAMEN = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August",
         "September", "Oktober", "November", "Dezember"]


def eintraege(tag):
    url = f"https://www.kuriose-feiertage.de/kalender/{MONATE[tag.month - 1]}/"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (zeitung)"})
    t = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "replace")
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", t, flags=re.S)
    zeilen = [z.strip() for z in html.unescape(re.sub(r"<[^>]+>", "\n", t)).splitlines() if z.strip()]
    kopf = f"{tag.day}. {NAMEN[tag.month - 1]}"
    naechster = f"{tag.day + 1}. {NAMEN[tag.month - 1]}"
    # Die Sprungleiste oben nennt jeden Tag einmal; der Abschnitt selbst ist das letzte Vorkommen.
    stellen = [i for i, z in enumerate(zeilen) if z == kopf]
    if not stellen:
        return url, []
    out = []
    for z in zeilen[stellen[-1] + 1:]:
        if z == naechster or re.fullmatch(r"\d{1,2}\. \w+", z):
            break
        out.append(z)
    return url, out


if __name__ == "__main__":
    tag = dt.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else dt.date.today()
    url, liste = eintraege(tag)
    print(url)
    for z in liste:
        print("-", z)
