# Fraukes Frühkurier – persönliche Tageszeitung (Ammerud, Oslo)

Täglicher Ablauf und Regeln stehen im Skill `.claude/skills/morgenzeitung/SKILL.md`.

- Nachrichtenlage (GitHub Action `nachrichtenlage.yml`, ~00:45): holt Feeds aus `profil/quellen.yaml` → `lage/heute.json`.
- Redaktion (Claude, geplante Aufgabe 02:40 Oslo): schreibt `ausgabe/<datum>.json`, ergänzt `archiv/meldungen.jsonl`, pusht.
- Druckerei (GitHub Action `drucken.yml`, ~05:17): holt Fakten frisch (`tools/fakten.py`), setzt HTML/PDF (`tools/build.py`), mailt an den HP-Drucker.
- Geheimnisse (SMTP, Druckeradresse) liegen nur in GitHub-Secrets. Nie ins Repo schreiben.
- Sprache der Zeitung: Deutsch.
