#!/usr/bin/env python3
"""Schickt druck/<datum>.pdf per SMTP an die ePrint-Adresse (GMX, web.de, Gmail, Webhuset …).

Umgebungsvariablen (in GitHub als Secrets): SMTP_USER, SMTP_PASSWORD, PRINTER_EMAIL
Bei Brevo zusätzlich SMTP_FROM = die bei Brevo bestätigte Absenderadresse.
Optional: SMTP_HOST, SMTP_PORT – sonst automatisch nach Absenderadresse
"""
import datetime as dt
import os
import re
import smtplib
import ssl
import sys
from email.message import EmailMessage
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
datum = sys.argv[1] if len(sys.argv) > 1 else dt.datetime.now(ZoneInfo("Europe/Oslo")).date().isoformat()
pdf = ROOT / "druck" / f"{datum}.pdf"

user, pw, an = os.environ["SMTP_USER"].strip(), os.environ["SMTP_PASSWORD"], os.environ["PRINTER_EMAIL"].strip()

# Server anhand der Absenderadresse erkennen; Repo-Variablen SMTP_HOST/SMTP_PORT haben Vorrang.
BEKANNT = {
    "gmx.de": ("mail.gmx.net", 587), "gmx.net": ("mail.gmx.net", 587), "gmx.at": ("mail.gmx.net", 587),
    "web.de": ("smtp.web.de", 587),
    "gmail.com": ("smtp.gmail.com", 465), "googlemail.com": ("smtp.gmail.com", 465),
    "verabing.no": ("smtp.webhuset.no", 465),
    "smtp-brevo.com": ("smtp-relay.brevo.com", 587),
}
standard_host, standard_port = BEKANNT.get(user.rsplit("@", 1)[-1].lower(), ("smtp.webhuset.no", 465))
host = os.environ.get("SMTP_HOST") or standard_host
port = int(os.environ.get("SMTP_PORT") or standard_port)

DPI = int(os.environ.get("DRUCK_DPI", "200"))


def druckfassung(pdf: Path) -> list[bytes]:
    """Jede Seite als eigene Graustufen-Bild-PDF – für HP ePrint.

    17./18.12.2026: ePrint druckte von der Original-PDF nur eine halbe Seite 2 → Bild-PDF.
    20.12.: farbige Bildseite nur teilweise → immer Graustufen.
    22.–24.12.: trotzdem fehlten mal Seite 1, mal Teile von Seite 2 (2,5 MB in einem Auftrag).
    Darum jetzt 200 dpi (etwa halb so groß) und **ein Auftrag pro Seite**, damit ein Abbruch
    nicht die ganze Zeitung trifft. Klappt das Umwandeln nicht, geht das Original raus.
    DRUCK_RASTER=0 schaltet die Umwandlung ab.
    """
    if os.environ.get("DRUCK_RASTER", "1") == "0":
        return [pdf.read_bytes()]
    import subprocess
    import tempfile
    try:
        from PIL import Image
        teile = []
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(["pdftoppm", "-r", str(DPI), "-png", str(pdf), f"{tmp}/s"], check=True, timeout=120)
            for f in sorted(Path(tmp).glob("s-*.png")):
                ziel = Path(tmp) / f"{f.stem}.pdf"
                Image.open(f).convert("L").save(ziel, resolution=DPI, quality=85)
                teile.append(ziel.read_bytes())
        if not teile:
            raise RuntimeError("keine Seiten")
        print(f"Druckfassung: {len(teile)} Seiten als Bild ({DPI} dpi), je " +
              ", ".join(f"{len(t) // 1024} KB" for t in teile) + ".")
        return teile
    except Exception as exc:  # noqa: BLE001 – lieber das Original drucken als gar nichts
        print(f"Bild-PDF fehlgeschlagen ({type(exc).__name__}: {exc}) – sende Original.")
        return [pdf.read_bytes()]


def senden(msg):
    ctx = ssl.create_default_context()
    if port == 465:
        with smtplib.SMTP_SSL(host, port, context=ctx, timeout=60) as s:
            s.login(user, pw); s.send_message(msg)
    else:
        with smtplib.SMTP(host, port, timeout=60) as s:
            s.starttls(context=ctx); s.login(user, pw); s.send_message(msg)


import time  # noqa: E402

# Bei Versanddiensten (Brevo) ist der Login keine Mailadresse – Absender kommt dann aus SMTP_FROM.
absender = (os.environ.get("SMTP_FROM") or "").strip() or user
teile = druckfassung(pdf)
# Nachdruck einzelner Seiten: DRUCK_SEITEN="1" oder "1,2" (leer = alle)
wahl = {int(x) for x in re.findall(r"\d+", os.environ.get("DRUCK_SEITEN", ""))}
auftraege = [(n, d) for n, d in enumerate(teile, 1) if not wahl or n in wahl]
for k, (n, daten) in enumerate(auftraege, 1):
    msg = EmailMessage()
    zusatz = f" – Seite {n}" if len(teile) > 1 else ""
    msg["From"], msg["To"], msg["Subject"] = absender, an, f"Fraukes Frühkurier {datum}{zusatz}"
    msg.set_content("")  # leerer Text, damit ePrint möglichst nur das PDF druckt
    name = f"{datum}-seite{n}.pdf" if len(teile) > 1 else pdf.name
    msg.add_attachment(daten, maintype="application", subtype="pdf", filename=name)
    senden(msg)
    print(f"{name} an den Drucker gesendet.")
    if k < len(auftraege):
        time.sleep(90)  # Seite 1 erst fertig drucken lassen, dann Seite 2
