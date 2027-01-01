# Fraukes Frühkurier – persönliche Tageszeitung (Ammerud, Oslo)

Täglicher Ablauf und Regeln stehen im Skill `.claude/skills/morgenzeitung/SKILL.md`.

- Nachrichtenlage (GitHub Action `nachrichtenlage.yml`, ~00:45): holt Feeds aus `profil/quellen.yaml` → `lage/heute.json`.
- Redaktion (Claude, geplante Aufgabe 02:40 Oslo): schreibt `ausgabe/<datum>.json`, ergänzt `archiv/meldungen.jsonl`, pusht.
- Die Redaktion stößt die Nachrichtenlage selbst an (`tools/github_lauf.sh`). Die Druckerei startet `uebernehmen.yml`
  nach der Übernahme nach `main` – die Redaktion prüft nur noch. GitHubs Zeitpläne sind nur Reserve.
- Druckerei (GitHub Action `drucken.yml`): holt Fakten frisch (`tools/fakten.py`), setzt HTML/PDF (`tools/build.py`), mailt an den HP-Drucker.
  Nachts (nach der Redaktion) nur PDF, **kein Versand**. Gedruckt wird um **9 Uhr Oslo**: Der Nachtlauf stellt
  `wecker.yml` (startet 08:45 den Morgendruck); GitHubs Zeitpläne nur Reserve (18.12. erst um 14 Uhr gestartet).
  `druck/<datum>.gesendet` verhindert Doppeldruck. Manuell sofort drucken: „Run workflow“ mit Häkchen.
  An HP geht eine **Bild-PDF (300 dpi, immer Graustufen)**, weil ePrint die Original-PDF nur halb druckte
  (17./18.12.) und von einer farbigen Bildseite ebenfalls nur einen Teil (20.12.).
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

## Rückmeldungen von Frauke (Stand 3.12.2026)
- **Querbezüge** gelobt („chapeau!“): Tag der Dominosteine + Wort „Domino“, Mondstaub-Kartoffeln im Aufmacher
  und im Comic. → Skill-Abschnitt „Querbezüge“.
- Wetter: Am 3.12. war es glatt in Ammerud (Regen bis mittags am 2.12., klare Nacht, −1 °C), das Blatt schwieg.
  Ursache: Die Glätteprüfung sah nur die Vorhersage ab Druckzeit, nicht den Regen vom Vortag.
  Neu (`tools/fakten.py` `glaette`): Vortag + Nacht von Open-Meteo (frei, ohne Schlüssel), Frost ≤ 0 °C
  nach ≥ 0,5 mm in 24 h = „überfrierende Nässe“, Hinweis mit „ab … bis … Uhr“ und Grund.
- Zu viel Luft: Artikel über 2 von 3 Spalten ohne Nachbarn, „Kurz notiert“ mit leerer Spalte. Der Satzbericht
  prüfte Zeilen mit nur einem Block nicht. Neu: `tools/pdf.cjs` verbreitert in jeder nicht vollen Zeile
  den längsten Block automatisch (Bericht „AUTOMATIK“).
- Quiz mit Auflösung am nächsten Tag: unerwünscht. Ersetzt durch **Buchstabengitter** (`raetsel`, deutsche
  Wörter aus der Ausgabe, Gitter erzeugt `tools/build.py`).

## Panne 4.12.2026: „Heute kein Inhalt“
- Zwei Druckläufe gleichzeitig: einer von der Redaktion (Schritt 10, `main` noch ohne Ausgabe → Notausgabe),
  einer von `uebernehmen.yml` (richtige Ausgabe). Der zweite scheiterte beim Speichern am Konflikt mit dem
  ersten, meldete aber „success“. Fix: Redaktion startet den Druck nicht mehr selbst; `drucken.yml` wartet bis
  8 Min. auf `ausgabe/<datum>.json`, überschreibt keinen vorhandenen Druck mit einer Notausgabe, neuerer Druck
  gewinnt bei Konflikten, und ein gescheitertes Speichern ist jetzt ein Fehler.

## Rückmeldungen von Frauke (Stand 5.12.2026)
- Zweiseitige Zeitung „gut gefüllt“ – gefällt. Inhalt ok.
- **KI-Neuigkeiten gehören ins Blatt, als Kurznachrichten auf Seite 1**: neuer Block `ki_kompakt` („KI kompakt“,
  `tools/build.py`), neues Ressort „KI-Lage“ in `profil/themen.md` (Modelle, Forschung, Regulierung, Positionen
  der Labore + Kritik). Branchen-/Firmenmeldungen hier ausdrücklich erwünscht (anders als „KI zum Selbermachen“).
  Geht es um Anthropic/Claude: Offenlegung im Feld `hinweis` (die Zeitung schreibt Claude).
- Neue Feeds: The Decoder (deutsch), Google DeepMind Blog. Anthropic hat keinen RSS-Feed (geprüft 5.12.).
- Fraukes Beispielmaterial (Labore fordern Regulierung, Stand 5.12.) liegt in `inbox.md` für die nächste Ausgabe.
- **„Die dümmsten Neuigkeiten des Tages“ aus dem Politiloggen** (Oslo, sonst Norwegen): neue Rubrik `politiloggen`
  auf Seite 2. `tools/nachrichtenlage.py` holt die Meldungen über die offene API
  `politiet.no/politiloggen/api/messagethreads` (Oslo = `districtIds=201`, geprüft 5.12.) und sortiert
  Gewalt, Waffen, Verletzte, Vermisste, Brände usw. vorab aus. Nur harmlos-absurde Fälle, nie nach unten treten.
  Auf Wunsch (5.12.) auch **Deutschland**: `blaulicht()` liest presseportal.de/blaulicht (alle Polizeimeldungen,
  ~20–50 Seiten à 30 pro Nacht, robots.txt erlaubt es) und filtert mit Skurril-/Tabu-Wortlisten. Rubrik heißt im Blatt
  jetzt „Polizei kurios“ (Feld bleibt `politiloggen`).

## Rückmeldungen von Frauke (Stand 7.12.2026)
- **Glätte**: Bei Dauerfrost um −2 °C ohne Niederschlag war es glatt, das Blatt schwieg (Regel verlangte Regen
  in 24 h). Neu in `tools/fakten.py` `glaette`: zweite Stufe „Vorsicht, glatt“ bei Frost + (Niederschlag in 72 h
  oder Tauwetter > +1 °C in 48 h oder Luftfeuchte ≥ 90 % = Reif). Rückwirkend geprüft: 3.12. Gefahr, 4.–7.12. möglich,
  2.12. (8 °C) nichts. Vergangene Stunden: Open-Meteo, bei Tageslimit Ausweich-Host historical-forecast-api.
- **Wetteraussichten** für die nächsten 3 Tage (MET) unter dem Wetter, mit ⚠ glatt pro Tag.
- Wikipedia-Abruf „Heute vor“ aus der Druckerei entfernt (ungenutzt, erzeugte „Technik:“-Fehlerzeilen).
- **Schreibstil**: Radfahren-Artikel „extrem schlecht und unverständlich“, Fusionsplasma unverständlich.
  Skill-Abschnitt „Schreiben“ neu: erzählen statt Telegramm, ein Gedanke pro Satz, Fachwörter übersetzen,
  Zahlen mit Maßstab, keine Etiketten „So war es bisher:“ mehr. Frauke sucht Beispieltexte, die sie mag →
  daraus `profil/stil.md` machen (hat dann Vorrang).
- **Wort des Tages** „Krippe“ langweilig: nur Wörter mit Überraschung, nie am selben Tag wie „Sprachspuren“.
- **Comic** unwitzig (Anspielung unverständlich): Witz muss ohne Vorwissen zünden, drei Ideen skizzieren.
- **Kunst** mehr (Monet-Todestag gelobt): Ressort „Kunst & Künstler“ ★★; **Lernecke Kunstgeschichte** sonntags
  (Feld `lernecke`, ein Werk pro Folge, chronologisch, mit gemeinfreiem Bild über Wikimedia
  `Special:FilePath/…?width=600` – die Commons-API ist von der Claude-Umgebung aus oft gedrosselt).
- **Polizei kurios** nicht täglich („Hund lief frei? Himmel, bitte nicht!“): täglich nur sammeln in
  `archiv/polizei_sammlung.jsonl`, **samstags** die 3–5 besten als „Polizei kurios – die Woche“. Hohe Messlatte.

## Wochenplan (Frauke, 8.12.2026) – Details im Skill-Abschnitt „Wochenplan“
- **Montag**: Polizei kurios – die Woche (Frauke teilt das mit Kollegen). Ersetzt „samstags“.
- **Freitag**: erweiterte Wochenendtipps Oslo **und Umgebung** (6–9 Einträge, Breite 2).
- **Samstag**: mehr Kunst und Stoff zum Sinnieren („Zum Weiterdenken“ mit Tipps zum Weiterforschen).
- **Sonntag**: Lernecke Kunstgeschichte, chronologischer Kurs – von Frauke bestätigt („das versuchen wir so“).

## Rückmeldung 10.12.2026
- KI-kompakt-Meldung zu ChatGPT und Gewalt „völlig unverständlich“ (Nominalstil, Insider-Begriffe, keine Einordnung).
  Neue Regeln im Skill „Kurzmeldungen verständlich schreiben“ (gilt für alle Kurzmeldungen) mit Vorher/Nachher-Beispiel.
- Der Wochenplan vom 7.12. hing lokal fest (Push-Prüfung antwortete nicht) und ist erst am 10.12. in `main`
  angekommen – bis dahin galt der alte Stand.
- Noch eine unverständliche Kurzmeldung (Dinosaurier-Zähne, „14 statt 21,4 Newton“, Ausgabe 10.12. – vor den neuen
  Regeln geschrieben). Jetzt Pflichtschritt „Verständlichkeitsprobe“ im Ablauf (Skill Schritt 7), Beispiel im Skill.
- **Comic-Bildtexte** standen nicht unter ihren Panels (Bild zentriert, Texte über volle Breite verteilt).
  Fix: `tools/build.py` `panel_spalten` misst die Panelränder im Bild, die Texte stehen in einem Raster genau darunter;
  der Rahmen ist so breit wie das Bild (CSS `.comic-rahmen` als Tabelle). Mit dem Comic vom 10.12. geprüft.

## Rückmeldung 11.12.2026
- Unterzeile Aufmacher („Sieben Jahre lang zog TOI-2535 b … – seit 2026 bleibt das aus.“) „elendig schlechte Schreibe,
  nicht mal ein richtiger deutscher Satz“. Wunsch: **Schreibe à la Spiegel.de** → `profil/stil.md` (Stilblatt,
  Vorrang vor allen Schreibregeln, mit Vorher/Nachher-Beispielen).
- Weil Regeln allein nicht greifen: **Schlussredaktion mit frischem Blick** als Pflichtschritt 7a – ein
  Unteragent (Agent-Werkzeug) liest Stilblatt + Ausgabe, schreibt schwache Texte neu (ohne neue Fakten) und
  benotet den Comic.
- Comic (Schlaftracker) „sehr doof, nicht lustig, nicht verständlich“: Sprecher nennen, Bild trägt den Witz,
  Alltagskomik vor Nachrichtensatire, Witzprobe + Note durch die Schlussredaktion.
- Polizei-Sammlung war seit 7.12. leer (Redaktion hat nicht gesammelt) → jetzt Pflichtpunkt im Ablauf (Schritt 3).
  Der erste Montagsblock am 14.12. fällt deshalb mager aus oder entfällt.

## Rückmeldung 14.12.2026
- **Frau Früh (Comic) „recht lustig“** – die Comic-Regeln vom 11.12. greifen.
- Wetter nahm zu viel Platz (zwei Glättezeilen + Aussichten). Neu in `tools/build.py` `tageskasten`: nur Ammerud
  mit Uhrzeiten, Sentrum in einer Zeile, Glätte in **einem** Satz („⚠ Glättegefahr: Ammerud ganztags, Sentrum ab
  15 Uhr – …“). **Aussichten und Sonne stehen jetzt in Spalte 2 unter „Unterwegs“.**
- KI kompakt (Riemann-Meldung) brach mitten im Satz ab: Seite 1 lief im Druck 19 mm über, die Verkleinerung
  stoppte bei 88 %, der Rest wurde abgeschnitten. Ursache: Probesatz der Redaktion mit Beispiel-Wetter (niedriger
  als echtes). Neu: Probesatz mit echten Fakten (`tools/fakten.py`), Verkleinerung bis 82 % mit WARNUNG, falls
  es dann immer noch nicht passt.

## Rückmeldung 19.12.2026
- **Druck um 9 Uhr per Mail hat geklappt** (Wecker + Bild-PDF).
- **Buchstabengitter spannender, gern schräg**: `tools/build.py` `buchstabengitter` verteilt jetzt feste Anteile
  (~40 % schräg, ~30 % rückwärts, davon die Hälfte schräg rückwärts), bevorzugt Kreuzungen und füllt zur Hälfte mit
  Buchstaben aus den gesuchten Wörtern (falsche Fährten). Geprüft an den Gittern vom 12.–19.12.: 6 von 10 Wörtern schräg.
- **„Natur vor der Tür“ nur Vögel = eintönig** (4.–19.12. nur Vögel, Seidenschwanz 3×): Skill verlangt jetzt
  Wechsel der Felder (Säugetiere, Insekten, Pilze/Flechten, Pflanzen, Himmel & Wetter, Wasser & Landschaft),
  höchstens jede dritte Folge ein Vogel.
- **Kunstkurse in „Oslo erleben“** (Kriterien von Frauke): Malen/Zeichnen, Druck/Grafik, Textil, Glas, Foto – keine Keramik;
  Workshops, mehrwöchige Kurse und offene Ateliers; nur Oslo; nur wenn etwas Gutes kommt. Skill-Abschnitt
  „Kunstkurse in Oslo erleben“.


## Panne 20.12.2026: Seite 2 nur teilweise gedruckt
- Druckauftrag kam um 9 Uhr, von Seite 2 aber nur ein Teil. Einziger Unterschied zum 19.12. (vollständig gedruckt):
  Seite 2 war in der Bild-PDF **farbig** (Kunstbild der Lernecke, Laokoon), Seite 1 grau. `tools/send_mail.py`
  ließ farbige Seiten farbig (RGB) – das verträgt HP ePrint offenbar nicht. Jetzt alle Seiten immer
  in **Graustufen**. Ob das reicht, zeigt der nächste Sonntag (Lernecke mit Bild) – Frauke fragen.

## Rückmeldung 20.12.2026 (nach dem Nachdruck – Graustufen haben geklappt)
- **Lernecke**: Epoche stand nirgends, Text „nichtssagend“, unklar, was man lernen soll. Neu: jede Folge = **eine
  Epoche**, das Werk ist nur das typische Beispiel. Felder `epoche` (name/zeit/ort) und `merkmale` (3 Punkte);
  `tools/build.py` setzt einen **Zeitstrahl** (`KUNSTKURS`) über die Überschrift und einen **Steckbrief**-Kasten.
  Textaufbau im Skill: Die Epoche → Das Beispiel (warum typisch) → Hinschauen → höchstens eine Anekdote → Zum Merken
  (über die Epoche) → Nächste Woche.
- **Bild mitten auf der Seite, daneben leer**: Bilder fließend einbauen. Lernecke-Bild jetzt links, Text daneben
  (`.lern-koerper`), Breite 3.
- **Quiz/Rätsel fehlte** (Buchstabengitter am 20.12. weggelassen) – gerade am Wochenende gewünscht, „eher mehr als
  weniger“. Neu: Buchstabengitter **täglich Pflicht**; Sa + So **Rätselreihe**: `wochenquiz` (Auflösung kopfüber im
  selben Kasten) + Buchstabengitter + **Sudoku** (automatisch Sa/So, `sudoku()` in `tools/build.py`, eindeutig lösbar).
- **Comic** (Schlittschuh/Stelzen): „hohl, doof, einfallslos“, erinnert an Snoopy – Alltagsszenen ohne Witz
  enttäuschen. Die Regel „Alltagskomik vor Nachrichtensatire“ (11.12.) hat das Gegenteil bewirkt. Frauke gefragt,
  was sie wirklich lustig findet – Antworten hier eintragen und den Comic-Abschnitt im Skill danach umbauen.

## Comic: Fraukes Antwort (28.12.2026)
- Comic vom 28.12. (Ruf-einen-Freund-an-Tag) wieder „schlecht, unlustig, langweilig, doof, uninteressant“.
- **Was sie mag**: „Nicht lustig“ (Joscha Sauer), „The Far Side“ (Gary Larson), „Das kleine Arschloch“ (Walter Moers)
  → absurd, schwarz, morbid, frech, Perspektivwechsel, meist Einzelbild mit trockener Unterschrift.
- Diagnose: 19.–28.12. fast immer dasselbe Muster (Frau Früh im Alltag, Lily sagt den Schlusssatz) – nett statt komisch.
- Umbau: Comic-Abschnitt im Skill neu; Einzelbild als Standard (`tools/bilder.py` 16:9, `tools/build.py` eine
  Bildunterschrift); Frau Früh höchstens jeden 2. Tag, Lily höchstens 1×/Woche; zehn Prämissen, erste drei streichen.

## Panne 22.12.2026: um 9 Uhr keine Zeitung
- Mail ging nachweislich um 09:00:06 an HP raus (Lauf grün, „Druckfassung: 2 Seiten“, `druck/2026-12-22.gesendet`).
  Das Problem lag also hinter Gmail (HP ePrint / Drucker). Frauke gebeten, Drucker und HP-Smart-Druckverlauf zu prüfen.
- Neu: `tools/hp_antwort.py` schaut nach dem Versand 10 Min. ins Postfach des Drucker-Gmail-Kontos (IMAP, gleiches
  App-Passwort) nach Fehlermeldungen von HP oder „unzustellbar“ und schreibt nur die Einordnung in
  `druck/<datum>.gesendet` (Repo und Logs sind öffentlich – keine Betreffzeilen/Adressen).
- **Tägliche Kontrolle**: geplante Claude-Aufgabe „Frühkurier Druckkontrolle“ (09:20 Oslo) prüft Lauf und
  `.gesendet` und meldet sich per Push nur bei Problemen.

## Panne 23.12.2026: Seite 1 fast leer gedruckt
- Das verschickte PDF war vollständig (Seite 1 mit 710 Wörtern, geprüft). Gedruckt kam nur Kopf + Spruch, Seite 2 ganz.
  Bisher brach mal Seite 2 (17., 18., 20.12.), jetzt Seite 1 ab – das Muster spricht für Abbrüche zwischen HP und
  Drucker (Übertragung/WLAN/Aufwachen), nicht für die PDF. HP hat um 9 Uhr eine Nachricht ins Drucker-Postfach geschickt
  (`hp: HP-Nachricht`); Inhalt bei Frauke erfragt. Druckkontrolle meldet „HP-Nachricht“ jetzt als Hinweis.
- 24.12.: wieder unvollständig (Seite 1 fehlte, Seite 2 halb). Neu in `tools/send_mail.py`: **200 dpi** (statt 300, je
  Seite ~700 KB statt 2,5 MB gesamt) und **eine Mail pro Seite**, 90 s Abstand. Text bei 200 dpi geprüft: gut lesbar.
- 25.12.: Seite 1 nur zum Bruchteil, Seite 2 ganz (wie 23./24.: immer der **erste** Auftrag des Morgens kaputt –
  Verdacht: Drucker wacht aus dem Tiefschlaf auf). Neu: „Run workflow“ hat Feld **„Nur diese Seiten drucken“**
  (`DRUCK_SEITEN`, z. B. `1`) für Nachdrucke einzelner Seiten.
- 27.12.: Seite 1 fehlte ganz, Seite 2 nur ansatzweise (trotz Einzelaufträgen, 200 dpi). Nachdruck um 09:43 verschickt.
- 31.12.: Seite 2 kam nur zu etwa einem Fünftel. Nachdruck nur Seite 2 um 09:55 verschickt (Lauf grün, HP-Nachricht ohne Fehlerwort).
- 1.1.2027: Seite 1 kam nur zu einem kleinen Teil. Nachdruck nur Seite 1 um 09:43 verschickt (Lauf grün, HP-Nachricht ohne Fehlerwort).
