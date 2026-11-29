#!/usr/bin/env python3
"""Schickt druck/<datum>.pdf per SMTP (Webhuset) an die ePrint-Adresse.

Umgebungsvariablen (in GitHub als Secrets): SMTP_USER, SMTP_PASSWORD, PRINTER_EMAIL
Optional: SMTP_HOST (Standard smtp.webhuset.no), SMTP_PORT (Standard 465)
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

host = os.environ.get("SMTP_HOST") or "smtp.webhuset.no"
port = int(os.environ.get("SMTP_PORT") or 465)
user, pw, an = os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"], os.environ["PRINTER_EMAIL"]

msg = EmailMessage()
msg["From"], msg["To"], msg["Subject"] = user, an, f"Fraukes Frühkurier {datum}"
msg.set_content("")  # leerer Text, damit ePrint möglichst nur das PDF druckt
msg.add_attachment(pdf.read_bytes(), maintype="application", subtype="pdf", filename=pdf.name)

ctx = ssl.create_default_context()
if port == 465:
    with smtplib.SMTP_SSL(host, port, context=ctx, timeout=60) as s:
        s.login(user, pw); s.send_message(msg)
else:
    with smtplib.SMTP(host, port, timeout=60) as s:
        s.starttls(context=ctx); s.login(user, pw); s.send_message(msg)
print(f"{pdf.name} an den Drucker gesendet.")
