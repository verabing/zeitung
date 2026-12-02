# Fraukes Frühkurier – persönliche Tageszeitung (Ammerud, Oslo)

Täglicher Ablauf und Regeln stehen im Skill `.claude/skills/morgenzeitung/SKILL.md`.

- Nachrichtenlage (GitHub Action `nachrichtenlage.yml`, ~00:45): holt Feeds aus `profil/quellen.yaml` → `lage/heute.json`.
- Redaktion (Claude, geplante Aufgabe 02:40 Oslo): schreibt `ausgabe/<datum>.json`, ergänzt `archiv/meldungen.jsonl`, pusht.
- Die Redaktion stößt Nachrichtenlage und Druckerei selbst an (`tools/github_lauf.sh`); GitHubs Zeitpläne sind nur Reserve.
- Druckerei (GitHub Action `drucken.yml`): holt Fakten frisch (`tools/fakten.py`), setzt HTML/PDF (`tools/build.py`), mailt an den HP-Drucker.
- Geheimnisse (SMTP, Druckeradresse) liegen nur in GitHub-Secrets. Nie ins Repo schreiben.
- Sprache der Zeitung: Deutsch.

## Betrieb (Stand 1.12.2026) – bitte zuerst lesen
- Die Redaktion läuft als **geplante Aufgabe „Frühkurier Redaktion“** (02:40 Oslo) in der Umgebung „zeitung“, Netzzugang unbegrenzt. GitHubs eigene Zeitpläne sind unzuverlässig und nur Reserve.
- Die geplante Aufgabe darf **nur auf Zweige `claude/…` pushen**, nicht auf `main`. `.github/workflows/uebernehmen.yml` übernimmt solche Zweige automatisch nach `main` und stößt die Druckerei an. Nicht erneut nach einem Schalter für `main` fragen.
- Mail an den Drucker: Der Workflow meldet „success“, auch wenn die Secrets SMTP_USER / SMTP_PASSWORD / PRINTER_EMAIL fehlen (Schritt wird dann still übersprungen). Secrets kann nur Frauke in GitHub anlegen; Claude sieht sie nicht. Eingerichtet ist die Mail noch nicht.
- Frauke bekommt die Zeitung als PDF (`druck/heute.pdf`), solange die Mail fehlt.

## Zusammenarbeit mit Frauke
- Immer **deutlich sagen, wenn Frauke etwas selbst tun muss** – dann nur eine kurze Schritt-für-Schritt-Anleitung. Was Claude selbst kann, selbst erledigen.
- Wenn etwas nicht erlaubt ist, das ausdrücklich sagen.
- Keine unnötigen Rückfragen, nichts als erledigt melden, was nicht geprüft ist.
- Erkenntnisse und Entscheidungen aus Gesprächen hier eintragen, damit sie nicht verloren gehen.

## Rückmeldungen von Frauke (Stand 2.12.2026)
- Frauke **liebt Skurriles**. „Heute ist …“: kuriose Tage von kuriose-feiertage.de (`tools/kuriose_tage.py`).
- „Heute vor …“ (Wikipedia-Automatik) war schlecht: abgeschnitten („…“), belanglos. Jetzt schreibt die Redaktion
  die 4. Spalte selbst (`spalte4`): nur relevante, vollständig erzählte Ereignisse, sonst „Wort des Tages“ oder „Kurios“.
- Spruch des Tages steht auf **Seite 1** (Band unter dem Kopf).
- Kurz notiert: Mischung gelobt. Gern gelesen: Datenschutz-Schalter (z. B. KI-Training widersprechen),
  Sicherheitslücken und konkrete Schutzschritte → fast täglich eine Meldung; Feed heise Security ergänzt.
- „Natur vor der Tür“ wechselt mit „Sprachspuren“ (Etymologie, Dialekte, Sprachstämme, KI-Entzifferung alter Schriften).
  Sprachen: Deutsch, Norwegisch, Englisch, Skandinavisch, etwas Französisch und Spanisch.
- QR-Codes zur Quelle: gefallen.
- Wetter: „Glättegefahr“ bei 8 °C war unglaubwürdig. Ursache: alte Regel (irgendwann am Tag ≤ 2 °C + irgendwann Regen,
  auch nachts um 23 Uhr). Neu: nur bei Niederschlag ≤ +1 °C oder Frost nach Nässe, 6–22 Uhr, mit Uhrzeit.
  Daten kommen von MET Norway für Ammerud (59.9585, 10.8725) – das war korrekt.
