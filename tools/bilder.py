#!/usr/bin/env python3
"""Zeichnet die Bilder des Tages mit der Gemini-API (läuft in der GitHub-Druckerei):

  - Comic "Frau Früh"       -> druck/<datum>-comic.jpg      (aus comic.panels[].bild)
  - Aufmacher-Illustration  -> druck/<datum>-aufmacher.jpg  (aus aufmacher.bild_idee)

Vorlagen: profil/Frau_Fruh.png (oder figur.png) für die Figur, bis zu 3 Bilder aus
profil/stil/ als Stilvorlage (Fraukes Doodles). Schlägt etwas fehl, endet das Skript
ohne Fehler – die Zeitung erscheint dann ohne das jeweilige Bild.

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
BILDTYPEN = (".png", ".jpg", ".jpeg")

DRUCK = ("Plenty of white paper background. ABSOLUTELY NO TEXT, no letters, no numbers, no speech "
         "bubbles, no captions, no logos, no signatures anywhere in the image.")

STIL_COMIC = ("A three-panel horizontal comic strip, panels side by side of equal width, separated by clean "
              "white gutters, each panel with a thin, slightly wobbly hand-drawn ink border. Style exactly like "
              "the reference images: loose, sketchy, lively black ink line drawing with light, transparent "
              "watercolour washes, with the sharp comic timing and expressive faces of a satirical "
              "editorial cartoon, "
              "warm, charmingly imperfect lines, simple backgrounds suggested with a few strokes. " + DRUCK)

STIL_EINZEL = ("A single-panel newspaper cartoon (one scene, no panel divisions), with a thin, slightly wobbly "
               "hand-drawn ink border. Style exactly like the reference images: loose, sketchy, lively black ink "
               "line drawing with light, transparent watercolour washes. Deadpan absurd humour like a classic "
               "single-panel gag cartoon: the characters act completely seriously in an absurd situation; "
               "expressive faces and body language carry the joke; simple backgrounds suggested with a few "
               "strokes. " + DRUCK)

STIL_ILLU = ("A single editorial newspaper illustration in loose ink line drawing with light watercolour washes, "
             "symbolic and calm rather than literal. Do not depict real, identifiable people. " + DRUCK)

# Fraukes Drucker druckt schwarz-weiß: Standard Graustufen. Repo-Variable COMIC_FARBE=ja schaltet Farbe ein.
FARBE = (os.environ.get("COMIC_FARBE") or "nein").lower() in ("ja", "yes", "true", "1")


def vorlage_bytes(pfad):
    """Vorlage auf weißen Grund legen (transparente PNGs!) und verkleinern -> JPEG-Bytes."""
    bild = Image.open(pfad)
    if bild.mode in ("RGBA", "LA", "P"):
        bild = bild.convert("RGBA")
        grund = Image.new("RGB", bild.size, "white")
        grund.paste(bild, mask=bild.split()[-1])
        bild = grund
    bild = bild.convert("RGB")
    bild.thumbnail((1024, 1024))
    puffer = io.BytesIO()
    bild.save(puffer, "JPEG", quality=88)
    return puffer.getvalue()


def figur():
    for muster in ("Frau_Fr*", "frau_fr*", "figur*"):
        for q in sorted((ROOT / "profil").glob(muster)):
            if q.suffix.lower() in BILDTYPEN:
                return q
    return None


def stilbilder():
    ordner = ROOT / "profil" / "stil"
    return sorted(p for p in ordner.glob("*") if p.suffix.lower() in BILDTYPEN)[:3] if ordner.exists() else []


def zeichne(prompt, vorlagen, format_, ziel):
    teile = [{"text": prompt}]
    for b in vorlagen:
        teile.append({"inline_data": {"mime_type": "image/jpeg",
                                      "data": base64.b64encode(vorlage_bytes(b)).decode()}})
    body = {"contents": [{"parts": teile}],
            "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": format_}}}
    req = urllib.request.Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{MODELL}:generateContent",
        data=json.dumps(body).encode(),
        headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"], "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            antwort = json.load(r)
    except urllib.error.HTTPError as err:
        print(f"{ziel.name}: Gemini-Fehler {err.code}: {err.read()[:400]!r}")
        return
    for kand in antwort.get("candidates", []):
        for teil in kand.get("content", {}).get("parts", []):
            daten = (teil.get("inlineData") or teil.get("inline_data") or {}).get("data")
            if daten:
                bild = Image.open(io.BytesIO(base64.b64decode(daten))).convert("RGB")
                if not FARBE:
                    bild = ImageOps.grayscale(bild)
                bild.thumbnail((2400, 2400))
                bild.save(ziel, "JPEG", quality=85, optimize=True)
                print(f"Gespeichert: {ziel.name} ({bild.size[0]}×{bild.size[1]})")
                return
    print(f"{ziel.name}: kein Bild geliefert:", json.dumps(antwort)[:400])


def comic(datum, c):
    panels = c.get("panels") or []
    if not panels:
        return
    farbe = ("Colours: soft, muted natural watercolour tones." if FARBE else
             "It will be printed in BLACK AND WHITE: use black ink with soft GREY watercolour washes only "
             "(light to mid greys, good contrast, no large dark areas).")
    einzel = len(panels) == 1
    stil_text = STIL_EINZEL if einzel else STIL_COMIC.replace("A three-panel", f"A {len(panels)}-panel")
    prompt, vorlagen = [stil_text, farbe], []
    f = figur()
    # Frau Früh ist keine Pflicht mehr (28.12.): Figurenvorlage nur, wenn sie vorkommt.
    if f and any("frau früh" in (p.get("bild") or "").lower() for p in panels):
        vorlagen.append(f)
        prompt.append("The FIRST reference image shows the main character 'Frau Früh' in several poses: "
                      "round face with rosy cheeks and a simple smile, wild, messy, windswept sandy-blond hair, "
                      "thin stick-like arms and legs, a simple loose white dress, sandals. Keep her look exactly "
                      "consistent with this reference and draw her in the same loose ink-and-watercolour style. "
                      "Show her in ONE pose per panel, as described. Draw only the characters the scene names. Her cat Lily is a large fluffy grey-and-white "
                      "Norwegian forest cat (draw her only when a panel mentions her).")
    stil = stilbilder()
    if stil:
        vorlagen += stil
        prompt.append(("The other reference images are the reader" if f and vorlagen[0] == f else "The reference images are the reader")
                      + "'s own ink-and-watercolour doodles: borrow "
                      "their line quality, watercolour feel and playfulness (do not copy their content or characters).")
    if einzel:
        prompt.append(f"Scene: {panels[0]['bild']}")
    else:
        for i, p in enumerate(panels, 1):
            prompt.append(f"Panel {i}: {p['bild']}")
    zeichne("\n".join(prompt), vorlagen, "16:9" if einzel else "21:9", ROOT / "druck" / f"{datum}-comic.jpg")


def aufmacher(datum, a):
    idee = (a or {}).get("bild_idee")
    if not idee:
        return
    zeichne(f"{STIL_ILLU}\nSubject: {idee}", [], "4:3", ROOT / "druck" / f"{datum}-aufmacher.jpg")


def main():
    datum = sys.argv[1] if len(sys.argv) > 1 else dt.datetime.now(ZoneInfo("Europe/Oslo")).date().isoformat()
    pfad = ROOT / "ausgabe" / f"{datum}.json"
    if not pfad.exists():
        print("Keine Ausgabe – keine Bilder.")
        return
    ausgabe = json.loads(pfad.read_text(encoding="utf-8"))
    for name, fn, teil in (("Aufmacher", aufmacher, ausgabe.get("aufmacher")), ("Comic", comic, ausgabe.get("comic"))):
        try:
            if teil:
                fn(datum, teil)
        except Exception as exc:  # noqa: BLE001 – ein Bild darf den Druck nie verhindern
            print(f"{name} fehlgeschlagen: {type(exc).__name__}: {exc}")


if __name__ == "__main__":
    main()
