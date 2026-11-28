# Morgenblatt – persönliche Tageszeitung für Vera (Ammerud, Oslo)

Täglicher Ablauf und Regeln stehen im Skill `.claude/skills/morgenzeitung/SKILL.md`.

- Redaktion (Claude, geplante Aufgabe ~03:00): schreibt `ausgabe/<datum>.json`, ergänzt `archiv/meldungen.jsonl`, pusht.
- Druckerei (GitHub Action `drucken.yml`, ~05:17): holt Fakten frisch (`tools/fakten.py`), setzt HTML/PDF (`tools/build.py`), mailt an den HP-Drucker.
- Geheimnisse (SMTP, Druckeradresse) liegen nur in GitHub-Secrets. Nie ins Repo schreiben.
- Sprache der Zeitung: Deutsch.
