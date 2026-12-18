#!/usr/bin/env python3
"""Schickt druck/<datum>.pdf per SMTP an die ePrint-Adresse (GMX, web.de, Gmail, Webhuset …).

Umgebungsvariablen (in GitHub als Secrets): SMTP_USER, SMTP_PASSWORD, PRINTER_EMAIL
Bei Brevo zusätzlich SMTP_FROM = die bei Brevo bestätigte Absenderadresse.
Optional: SMTP_HOST, SMTP_PORT – sonst automatisch nach Absenderadresse
"""
import datetime as dt
import os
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

def druckfassung(pdf: Path) -> bytes:
    """PDF als Bilder (300 dpi) neu verpacken – für HP ePrint.

    17./18.12.2026: ePrint druckte von der Original-PDF (Schriften, eingebettete Grafik) nur
    eine halbe Seite 2. Eine Bild-PDF muss HPs Dienst nicht mehr selbst setzen. Klappt das
    Umwandeln nicht, geht das Original raus. DRUCK_RASTER=0 schaltet es ab.
    """
    if os.environ.get("DRUCK_RASTER", "1") == "0":
        return pdf.read_bytes()
    import subprocess
    import tempfile
    try:
        from PIL import Image, ImageChops
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(["pdftoppm", "-r", "300", "-png", str(pdf), f"{tmp}/s"], check=True, timeout=120)
            seiten = []
            for f in sorted(Path(tmp).glob("s-*.png")):
                im = Image.open(f).convert("RGB")
                r, g, b = im.split()
                bunt = max(ImageChops.difference(r, g).getextrema()[1], ImageChops.difference(r, b).getextrema()[1]) > 24
                seiten.append(im if bunt else im.convert("L"))
            if not seiten:
                raise RuntimeError("keine Seiten")
            ziel = Path(tmp) / "druck.pdf"
            seiten[0].save(ziel, save_all=True, append_images=seiten[1:], resolution=300, quality=85)
            daten = ziel.read_bytes()
        print(f"Druckfassung: {len(seiten)} Seiten als Bild, {len(daten) // 1024} KB.")
        return daten
    except Exception as exc:  # noqa: BLE001 – lieber das Original drucken als gar nichts
        print(f"Bild-PDF fehlgeschlagen ({type(exc).__name__}: {exc}) – sende Original.")
        return pdf.read_bytes()


msg = EmailMessage()
# Bei Versanddiensten (Brevo) ist der Login keine Mailadresse – Absender kommt dann aus SMTP_FROM.
absender = (os.environ.get("SMTP_FROM") or "").strip() or user
msg["From"], msg["To"], msg["Subject"] = absender, an, f"Fraukes Frühkurier {datum}"
msg.set_content("")  # leerer Text, damit ePrint möglichst nur das PDF druckt
msg.add_attachment(druckfassung(pdf), maintype="application", subtype="pdf", filename=pdf.name)

ctx = ssl.create_default_context()
if port == 465:
    with smtplib.SMTP_SSL(host, port, context=ctx, timeout=60) as s:
        s.login(user, pw); s.send_message(msg)
else:
    with smtplib.SMTP(host, port, timeout=60) as s:
        s.starttls(context=ctx); s.login(user, pw); s.send_message(msg)
print(f"{pdf.name} an den Drucker gesendet.")
