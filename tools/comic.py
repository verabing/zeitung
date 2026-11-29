#!/usr/bin/env python3
"""Zeichnet den Comic des Tages mit der Gemini-API -> druck/<datum>-comic.jpg

Liest die Bildbeschreibungen aus ausgabe/<datum>.json ("comic.panels[].bild").
profil/figur.png (Figurenvorlage) und bis zu 3 Bilder aus profil/stil/ (Stilvorlage,
z. B. Fraukes Doodles) werden mitgeschickt, wenn vorhanden.
Schlägt etwas fehl, endet das Skript ohne Fehler – die Zeitung erscheint dann ohne Bild.

Umgebung: GEMINI_API_KEY (Secret), optional GEMINI_IMAGE_MODEL (Repo-Variable).
"""
import base64
import datetime as dt
import io
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
MODELL = os.environ.get("GEMINI_IMAGE_MODEL") or "gemini-2.5-flash-image"

STIL = (
    "A three-panel horizontal comic strip, panels side by side of equal width, separated by "
    "clean white gutters, each panel with a thin black border. Style: elegant black-and-white "
    "ink illustration, ligne claire, confident clean linework, subtle grey wash shading, "
    "Scandinavian newspaper cartoon feel, warm and witty. Optimised for a black-and-white home "
    "printer: high contrast, no large solid black areas. ABSOLUTELY NO TEXT, no letters, no "
    "speech bubbles, no captions, no signatures anywhere in the image."
)


def main():
    datum = sys.argv[1] if len(sys.argv) > 1 else dt.datetime.now(ZoneInfo("Europe/Oslo")).date().isoformat()
    pfad = ROOT / "ausgabe" / f"{datum}.json"
    if not pfad.exists():
        print("Keine Ausgabe – kein Comic.")
        return
    comic = json.loads(pfad.read_text(encoding="utf-8")).get("comic") or {}
    panels = comic.get("panels") or []
    if not panels:
        print("Ausgabe enthält keine Comic-Panels.")
        return

    prompt = [STIL]
    bilder = []
    kandidaten = [q for muster in ("figur.*", "Frau_Fr*.*", "frau_fr*.*")
                  for q in (ROOT / "profil").glob(muster) if q.suffix.lower() in (".png", ".jpg", ".jpeg")]
    figur = kandidaten[0] if kandidaten else None
    if figur:
        bilder.append(figur)
        prompt.append("Reference image 1 shows the main character 'Frau Früh' in several poses "
                      "(and possibly her Norwegian forest cat Lily): keep her look exactly consistent "
                      "with this reference - face, hair, clothing, proportions - and draw her in the "
                      "same cartoon style. Draw her in ONE pose per panel, as the panels describe.")
    stil = sorted(p for p in (ROOT / "profil" / "stil").glob("*") if p.suffix.lower() in (".png", ".jpg", ".jpeg"))[:3]
    if stil:
        bilder += stil
        prompt.append("The remaining reference images are doodles by the reader: borrow their line quality, "
                      "playfulness and drawing style for the whole strip (do not copy their content).")
    if comic.get("figuren"):
        prompt.append("Characters: " + comic["figuren"])
    for i, p in enumerate(panels, 1):
        prompt.append(f"Panel {i}: {p['bild']}")

    teile = [{"text": "\n".join(prompt)}]
    for b in bilder:
        mime = "image/png" if b.suffix.lower() == ".png" else "image/jpeg"
        teile.append({"inline_data": {"mime_type": mime, "data": base64.b64encode(b.read_bytes()).decode()}})
    body = {
        "contents": [{"parts": teile}],
        "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": "21:9"}},
    }
    req = urllib.request.Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{MODELL}:generateContent",
        data=json.dumps(body).encode(),
        headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"], "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            antwort = json.load(r)
    except urllib.error.HTTPError as err:
        print(f"Gemini-Fehler {err.code}: {err.read()[:500]!r}")
        return
    for kand in antwort.get("candidates", []):
        for teil in kand.get("content", {}).get("parts", []):
            daten = (teil.get("inlineData") or teil.get("inline_data") or {}).get("data")
            if daten:
                bild = Image.open(io.BytesIO(base64.b64decode(daten)))
                bild = ImageOps.grayscale(bild)
                bild.thumbnail((2400, 2400))
                ziel = ROOT / "druck" / f"{datum}-comic.jpg"
                bild.save(ziel, "JPEG", quality=85, optimize=True)
                print(f"Comic gespeichert: {ziel.name} ({bild.size[0]}×{bild.size[1]})")
                return
    print("Gemini hat kein Bild geliefert:", json.dumps(antwort)[:500])


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001 – Comic darf den Druck nie verhindern
        print(f"Comic fehlgeschlagen: {type(exc).__name__}: {exc}")
