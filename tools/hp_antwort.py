#!/usr/bin/env python3
"""Schaut nach dem Versand ins Postfach des Drucker-Gmail-Kontos, ob HP ePrint oder der
Mailserver etwas zurückgeschickt hat (Fehlermeldung, unzustellbar). 22.12.2026: Mail ging
um 09:00 raus, gedruckt wurde nichts – ohne diesen Blick merkt das niemand.

Liest nur Kopfzeilen (Absender, Betreff), schreibt nur eine Einordnung in die Datei
druck/<datum>.gesendet – das Repo ist öffentlich, also keine Betreffzeilen oder Adressen.
Umgebung: SMTP_USER, SMTP_PASSWORD (Gmail-App-Passwort gilt auch für IMAP).
Aufruf: hp_antwort.py <versandzeit-unix> [minuten]
"""
import datetime as dt
import email
import email.header
import email.utils
import imaplib
import os
import re
import sys
import time
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
seit = float(sys.argv[1]) if len(sys.argv) > 1 else time.time()
minuten = int(sys.argv[2]) if len(sys.argv) > 2 else 10
user, pw = os.environ["SMTP_USER"].strip(), os.environ["SMTP_PASSWORD"]
datum = dt.datetime.now(ZoneInfo("Europe/Oslo")).date().isoformat()
marke = ROOT / "druck" / f"{datum}.gesendet"

FEHLER = re.compile(r"fail|error|fehl|nicht gedruckt|could not|unable|cannot|rejected|abgelehnt|offline|"
                    r"undeliver|unzustell|delivery status|returned|not delivered", re.I)


def text(h):
    return str(email.header.make_header(email.header.decode_header(h or "")))


def antworten():
    with imaplib.IMAP4_SSL("imap.gmail.com", 993, timeout=60) as m:
        m.login(user, pw)
        m.select("INBOX", readonly=True)
        tag = dt.datetime.fromtimestamp(seit - 86400).strftime("%d-%b-%Y")
        _, ids = m.search(None, f"(SINCE {tag})")
        funde = []
        for i in ids[0].split()[-40:]:
            _, daten = m.fetch(i, "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])")
            kopf = email.message_from_bytes(daten[0][1])
            wann = email.utils.parsedate_to_datetime(kopf["Date"]).timestamp() if kopf["Date"] else 0
            von, betreff = text(kopf["From"]).lower(), text(kopf["Subject"])
            if wann < seit - 60 or user.lower() in von:
                continue
            if re.search(r"mailer-daemon|postmaster", von):
                funde.append("UNZUSTELLBAR (Mailserver hat die Mail zurückgeschickt)")
            elif re.search(r"\bhp\b|hp\.com|hpsmart|hpeprint|hpconnected", von):
                funde.append("HP MELDET FEHLER" if FEHLER.search(betreff) else "HP-Nachricht (kein Fehlerwort im Betreff)")
        return funde


ende = time.time() + minuten * 60
funde = []
while True:
    try:
        funde = antworten()
    except Exception as exc:  # noqa: BLE001
        print(f"Postfach nicht lesbar: {type(exc).__name__}")
        funde = None
    if funde or time.time() > ende:
        break
    time.sleep(60)

zeit = dt.datetime.fromtimestamp(seit, ZoneInfo("Europe/Oslo")).strftime("%H:%M")
if funde is None:
    ergebnis = "Postfach nicht lesbar – HP-Rückmeldung unbekannt"
elif funde:
    ergebnis = "; ".join(sorted(set(funde)))
else:
    ergebnis = f"keine Rückmeldung von HP in {minuten} Min. (HP meldet sich meist nur bei Fehlern)"
marke.write_text(f"gesendet {zeit}\nhp: {ergebnis}\n", encoding="utf-8")
print(f"HP-Rückmeldung: {ergebnis}")
