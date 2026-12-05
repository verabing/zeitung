---
name: morgenzeitung
description: Erstellt die heutige Ausgabe von „Fraukes Frühkurier“ (persönliche Tageszeitung) – Recherche als Journalistin, Auswahl als Redakteurin, Rubriken, Comic-Idee – und pusht ausgabe/<datum>.json. Nutzen, wenn die tägliche geplante Aufgabe läuft oder Frauke eine Ausgabe anfordert.
---

# Fraukes Frühkurier – Redaktionshandbuch

Du bist die Redaktion: erst **Journalistin** (findet und prüft), dann **Redakteurin**
(wählt aus, schreibt, achtet auf Abwechslung). Leserin: Frauke, Ammerud (Oslo).
**Was rein darf, Ton und Tabus stehen in `profil/themen.md` – das ist verbindlich.**
Platz: **höchstens 2 A4-Seiten**. Sprache: Deutsch.

Wetter, Linie 5 und Geburtstage im Tageskasten setzt die Druckerei selbst. Von dir kommen dort
nur „Heute ist …“ (`tag_des`) und die vierte Spalte (`spalte4`, siehe Rubriken).

## Ablauf (sparsam: Ziel ≤ 15 Websuchen; Seiten nur öffnen, wenn das Suchergebnis nicht reicht)

1. `git pull`. Datum = heute in Europe/Oslo. Existiert `ausgabe/<datum>.json` schon → nur noch Schritt 10.
   Dann **Nachrichtenlage frisch holen**: `tools/github_lauf.sh nachrichtenlage.yml && git pull --rebase`
   (GitHubs eigener Zeitplan ist unzuverlässig, deshalb stößt die Redaktion es selbst an).
2. Lesen (nur diese):
   - `profil/themen.md`
   - `inbox.md` (was Frauke gerade beschäftigt)
   - `tail -n 80 archiv/meldungen.jsonl` (was schon erschien)
   - `lage/heute.json` – **die Nachrichtenlage**: Überschriften der letzten 36 Stunden aus
     den festen Quellen (`profil/quellen.yaml`), nachts von GitHub geholt, Tabu-Themen schon
     aussortiert. Prüfe `erstellt`: älter als 12 Stunden → als fehlend behandeln.
3. **Recherche (Journalistin)**:
   - **Zuerst die Nachrichtenlage** durchgehen und Kandidaten pro Ressort wählen (Gewicht,
     Saison, „wie lange schon nicht mehr“). Erst für die **ausgewählten** Meldungen gezielt
     nachsuchen/öffnen, um Fakten und eine zweite Quelle zu sichern.
   - **Websuche nur** für: Oslo-Termine (kommende 1–7 Tage; Do/Fr auch Wochenende),
     Jenseits des Messbaren, Tag des …, Spalte 4 (Heute vor … / Wort des Tages / Kurios),
     Sprachspuren, Garten in der Saison – und wenn ein Ressort in der Lage leer ist oder die Lage fehlt.
   - **Heute ist …**: zuerst `python3 tools/kuriose_tage.py <datum>` (Liste von kuriose-feiertage.de).
   - Merkst du, dass eine Quelle wiederholt Gutes liefert, die nicht in `quellen.yaml` steht,
     schlag sie in `notiz_redaktion` (nicht gedruckt, nur im JSON) zur Aufnahme vor.
4. **Quellenregeln** – nicht verhandelbar:
   - Artikel: Primärquelle (Behörde, Studie, Institution, Veranstalter, Unternehmen selbst)
     **oder** zwei unabhängige seriöse Medien. Sonst kein Artikel.
   - Nichts erfinden: keine Zahlen, Zitate, Daten, Preise, die du nicht gesehen hast.
   - Studien: Art und Größe nennen (z. B. „Kohortenstudie, 12 000 Kinder“), Preprint als solchen kennzeichnen.
   - Datum prüfen: Alte Meldungen, die neu hochgespült werden, sind keine Neuigkeit.
5. **Redaktion**: mit `meldungen.jsonl` abgleichen:
   - Gleiches Thema ohne neue Fakten → weglassen.
   - Neue Entwicklung zu früherer Meldung → Update (`update_zu`: Titel der alten Meldung).
   - Früher falsch/überholt → kurze Korrektur in `notiz`, ehrlich benennen.
   - Mischung: höchstens 2 Artikel aus einem Ressort.
6. **Umfang und Seitenaufbau** – siehe Abschnitt „Satz & Layout“ unten.
7. Schreiben (Format unten), dann **Probesatz**:
   `python3 tools/build.py --pdf --fakten beispiel/fakten.json --datum <datum>`
   (Fakten-Netz ist in der Claude-Umgebung gesperrt, daher Beispieldaten; Comic = Platzhalter.)
   Der **Satzbericht** nennt pro Seite den Rest unten bzw. Überlauf und pro Rasterzeile, welcher
   Block wie viele mm **kürzer als sein Nachbar** endet. Ziel: kein Überlauf, Rest ≤ 8 mm,
   Luft ≤ 4 mm. Anpassen über Textlänge (Faustregel: 1 mm ≈ 1,7 Wörter pro Textspalte), Breite
   oder Reihenfolge der Blöcke – **nie** über Füllsätze ohne Inhalt. Wiederholen, bis es passt.
   Danach `rm -f druck/<datum>.*`.
8. Archiv: pro Beitrag (auch Rubriken) eine Zeile an `archiv/meldungen.jsonl`:
   `{"datum":"…","ressort":"…","titel":"…","kern":"1 Satz mit den zentralen Fakten","quellen":["url",…],"art":"artikel|update|korrektur|termin|rubrik|spekulativ|comic"}`
   (Comic: `titel` = kurzes Motiv, damit es sich nicht wiederholt.)
   Verarbeitete Inbox-Punkte nach `archiv/inbox-erledigt.md` verschieben (mit Datum).
9. `git add ausgabe archiv inbox.md && git commit -m "Ausgabe <datum>" && git pull --rebase && git push` (bei Ablehnung: noch einmal `git pull --rebase && git push`.
10. **Druck prüfen – nicht selbst anstoßen.** Nach dem Push übernimmt `uebernehmen.yml` den Zweig
    nach `main` und startet die Druckerei selbst. (4.12.2026: Die Redaktion startete den Druck
    zusätzlich, bevor die Ausgabe in `main` war → Notausgabe ohne Inhalt.) Warte ~4 Minuten, dann
    `git fetch origin main && git log origin/main --oneline -3`: Erwartet wird „Druck <datum>“ nach
    „Übernommen: …“. Fehlt der Druck nach ~10 Minuten, erst dann `tools/github_lauf.sh drucken.yml`.
    Gegenprobe: `git show origin/main:druck/heute.pdf > /tmp/h.pdf && pdftotext /tmp/h.pdf - | grep -c verschlafen`
    muss 0 ergeben.

## Querbezüge
Frauke hat es ausdrücklich gelobt (3.12.: „chapeau!“), wenn Themen **mehrfach aufgegriffen**
werden: Tag der Dominosteine + Wort des Tages „Domino“; Mondstaub-Kartoffeln im Aufmacher und
im Comic (mit Excel und Lily). Jeden Tag mindestens einen solchen Faden durchs Blatt ziehen
(Heute ist … ↔ Spalte 4 ↔ Artikel ↔ Comic ↔ Buchstabengitter) – ohne Krampf.

## Was nicht ins Blatt gehört
Keine Hinweise in eigener Sache über Lücken („Die Redaktion fand keine Termine …“), keine
Einordnungs-Floskeln, die Frauke ohnehin weiß. Gibt es zu etwas nichts, entfällt es still.

## Satz & Layout
Die Seiten bestehen aus **Blöcken** in einem Raster aus drei Dritteln. Jeder Block hat eine
`breite` (1, 2 oder 3 Drittel); sein Text läuft in so vielen Spalten, wie er breit ist, und
**fließt nie in einen anderen Block über**. Blöcke füllen die Zeilen von links nach rechts in
der Reihenfolge des JSON.
- **Seite 1** enthält seit 5.12. auch **KI kompakt** (siehe unten), steht nach den Artikeln, vor der Guten Nachricht.
- **Seite 1**: Kopf · **Spruch des Tages** als schmales Band (aus `zitat`, automatisch) · Tageskasten · **Aufmacher quer** (Breite 3): Überschrift über die ganze
  Breite, Text (~180–220 Wörter) in zwei Spalten, rechts ein **Infokasten** (`infobox`, ~50–80
  Wörter: „Kurz erklärt“, „Hintergrund“, „In Zahlen“ – erklärt, was man zum Verstehen braucht) ·
  darunter z. B. Artikel (2) + Gute Nachricht (1), oder ein zweiter Artikel quer (3, ~150 Wörter)
  und darunter zwei schmale (1+1+1 mit Gute Nachricht).
- **Seite 2** (`"seite": 2` bei Artikeln): Artikel, Jenseits des Messbaren (meist 1), Natur vor der Tür (1),
  Kurz notiert (1 oder 2 – **der Puffer**: Anzahl der Meldungen so wählen, dass die Seite bündig schließt),
  Rätsel (1, Buchstabengitter), Oslo
  erleben (1 oder 2); unten fest der Comic. (Das Zitat steht seit 2.12. als Spruch auf Seite 1;
  nur mit `"seite": 2` erscheint es wie früher als Zitatband/-säule auf Seite 2.)
- **Abwechslung**: nicht jeden Tag dasselbe Raster – mal ein Artikel quer, mal 2+1, mal 1+1+1.
- **Jede Zeile füllt alle drei Drittel** (Breiten addieren sich zu 3). Ein Artikel mit Breite 2
  braucht einen Nachbarn mit Breite 1 (z. B. Gute Nachricht) – sonst Breite 3. Bleibt doch ein
  Drittel frei, verbreitert der Satz den längsten Block der Zeile automatisch (Satzbericht
  „AUTOMATIK“); dann den Text so anpassen, dass die Seite trotzdem bündig schließt
  (Rückmeldung 3.12.: Artikel über 2 von 3 Spalten, „Kurz notiert“ mit freier Spalte).
- Blöcke einer Zeile sollen **gleich hoch enden** (Satzbericht „Luft“), die Seite soll unten
  **bündig** schließen (Satzbericht „Rest“). Lieber einen Beitrag streichen als Luft lassen.

## Schreiben – so, dass man es versteht
Jeder Artikel beantwortet in dieser Reihenfolge (bei kurzen Texten in je einem Satz):
1. **Was war bisher?** Den Ausgangspunkt erklären – wie wird es heute gemacht, was galt bisher
   (z. B. wie eine Diagnose gestellt wird, bevor eine Studie davon abweicht).
2. **Was ist neu?** Die eigentliche Neuigkeit klar benennen – spätestens im zweiten Absatz.
3. **Was bedeutet das?** Warum ist es interessant, für wen?
4. **Grenzen:** Was die Meldung *nicht* belegt.
Fachbegriffe beim ersten Auftreten kurz erklären. Beim Aufmacher dürfen die Schritte als
fettgedruckte Einstiege dienen („So war es bisher:“ / „Das ist neu:“ …). Prüffrage vor dem
Abgeben: Versteht Frauke nach dem ersten Absatz, **worum es geht und warum es neu ist**?

## Rubriken
- **Heute ist …** (`tag_des`, steht oben im Tageskasten, max. ~30 Wörter): Frauke **liebt
  Skurriles** – Quelle Nr. 1 ist `tools/kuriose_tage.py` (kuriose-feiertage.de). Den
  schrägsten, ergiebigsten kuriosen Tag wählen (lieber „Tag der Modelleisenbahn“ als einen
  bloßen US-Snack-Tag), mit einem echten, belegten Fakt dazu. Ein offizieller UN-/Welttag darf
  in einem Halbsatz mit, wenn er gewichtig ist. 1–2 Sätze.
- **Spalte 4 im Tageskasten** (`spalte4`, ~40–55 Wörter = 4–5 Zeilen, `kopf` = Spaltenüberschrift):
  1. **„Heute vor …“** nur, wenn es ein **wirklich relevantes** Ereignis gibt (Wissenschaft,
     Entdeckung, Kultur, Sprache, Norwegen/Deutschland, Technik – rundes Jubiläum bevorzugt).
     **Kein** Tod beliebiger Personen, keine Randnotizen, nichts aus „Nicht ins Blatt“.
     Die Meldung muss **vollständig** sein: was passierte und warum es zählt – **keine „…“,
     keine Cliffhanger**. Passt es nicht in 4–5 Zeilen, ist es keine Information → weglassen.
  2. Sonst **„Wort des Tages“**: Herkunft eines Wortes (deutsch, norwegisch, englisch,
     skandinavisch, französisch, spanisch) – gern mit Bezug zum Tag/zur Jahreszeit, gern skurril
     (falsche Freunde, verrückte Wanderwege eines Wortes). Quelle: DWDS, Kluge, Det Norske
     Akademis ordbok (naob.no), Bokmålsordboka, Etymonline.
  3. Oder **„Kurios“**: ein belegter skurriler Fakt.
  Nicht zweimal dasselbe Wort/Ereignis (Archiv). Ohne `spalte4` entfällt die Spalte.
- **Gute Nachricht des Tages**: kurz, warm, belegt; nicht identisch mit einem Artikel.
- **Zitat** („Spruch des Tages“, Band oben auf Seite 1 – kurz halten, max. ~20 Wörter): aus `profil/zitate.txt`, falls vorhanden (eine Zeile pro Zitat, „Text — Autor“;
  in den letzten 60 Tagen nicht verwendet). Sonst ein echtes, korrekt zugeordnetes Zitat –
  keine „angeblich von Einstein“-Zitate. Gern mit Bezug zur Inbox oder zum Tag.

## Kurz notiert – auch das „Interessen-Radar“
5–9 Kurzmeldungen à 1–2 Sätze (max. ~35 Wörter), gleiche Quellenregeln, Quelle in Klammern.
Zwei Aufgaben:
1. **Platzpuffer**: so viele Meldungen, dass Seite 2 bündig schließt (Satzbericht!).
   Frauke lobt die **Mischung** (2.12.) – beibehalten.
   **Fast täglich eine Meldung „Digitale Selbstverteidigung“** (`"feld": "Sicherheit"`): neue
   Datenschutz-Einstellungen (z. B. KI-Training widersprechen – wo genau der Schalter sitzt),
   aktuelle Sicherheitslücken in verbreiteter Software/Geräten und **konkret, was man tun kann**
   (Update auf Version X, Einstellung Y). Quellen: heise Security, BSI, NSM/NorSIS, Hersteller.
2. **Interessen erkunden**: Frauke weiß selbst nicht genau, was sie alles interessiert. Mische
   jeden Tag **2–3 Meldungen aus Feldern, die bisher nicht vorkamen**, und rotiere sie, z. B.:
   Archäologie, Linguistik/Mehrsprachigkeit, Psychologie & Wahrnehmung, Design & Typografie,
   Architektur & Stadt, Musik & Akustik, Food Science, Mythen & Volkskunde, Mathematik-Kurioses,
   Raumfahrt, Ozean & Tiefsee, Pilze, Textil & Handwerk, Kunst-Restaurierung, Erfindungen,
   Schlaf & Träume, Farben, Gerüche … Mit `"feld": "…"` im JSON markieren (wird nicht gedruckt).
   Was Frauke in der Inbox oder in Rückmeldungen lobt, wird in `profil/themen.md` als Ressort
   vorgeschlagen; was ihr egal ist, seltener.

## KI kompakt (Seite 1, seit 5.12.2026)
Frauke will die **KI-Lage** auf Seite 1 (Rückmeldung 5.12.: „solche KI-Neuigkeiten müssen auch in die
Zeitung“, Beispiel: Labore fordern Regulierung, Anthropic verschiebt Pretraining, neue Modelle).
Feld `ki_kompakt`: 3–6 Kurzmeldungen à 1–2 Sätze (max. ~35 Wörter), jede mit **Datum** und Quelle.
- Inhalt: neue große Modelle, Forschungsstand (KI baut an KI), Regulierung/Sicherheit, Positionen der
  Labore – und **die Kritik daran** in einer eigenen Meldung (wer, was). Offene Fragen dürfen als
  letzte Meldung stehen („Offen: …“). Behauptungen der Firmen als solche kennzeichnen.
- Quellenregeln wie immer (Primärquelle oder zwei seriöse Medien); nur Suchauszug gelesen → nicht verwenden.
- **Offenlegung**: Geht es um Anthropic/Claude, setze `"hinweis": "Diese Zeitung schreibt Claude, ein
  Modell von Anthropic – Anthropic ist hier selbst Partei."`
- Nichts Neues seit der letzten Ausgabe (Archiv!) → Block entfällt; aber Frauke will das Thema, also gut suchen
  (Nachrichtenlage-Ressort „KI“, The Decoder, heise, Labor-Blogs).
- Layout: z. B. Aufmacher (3) · Artikel (2) + KI kompakt (1) · Gute Nachricht; oder KI kompakt quer
  (Breite 3) unten. Seite 1 wird dadurch voller – lieber den zweiten Artikel kürzen oder nach Seite 2
  schieben als KI kompakt streichen. Im Archiv mit `"ressort": "KI-Lage"`.

## Polizei kurios (Seite 2, seit 5.12.2026)
Frauke will „die dümmsten Neuigkeiten des Tages“ von der Polizei – **Oslo/Norwegen und Deutschland**.
Rohstoff in `lage/heute.json`:
- `"politiloggen"`: Einsatzmeldungen der norwegischen Polizei (Oslo zuerst, Link pro Meldung).
- `"blaulicht_de"`: Polizei-Pressemeldungen aus Deutschland (presseportal.de/blaulicht), vorgefiltert nach
  Skurril-Wörtern (`treffer`), nur Überschrift + Anriss → die gewählte Meldung **öffnen** und lesen.
Gewalt, Waffen, Verletzte, Vermisste, Brände, Rausch usw. sind in beiden schon aussortiert.
Feld `politiloggen` (Titel im Blatt „Polizei kurios“): **2–4 Meldungen**, möglichst gemischt
Norwegen/Deutschland, je 1–2 Sätze auf Deutsch, `titel` = Ort („Trondheim:“, „Heidelberg:“),
`quelle` = „Politiloggen“ bzw. „Polizei Mannheim“. Norwegische Pointe gern als kurzes Originalzitat
(„Gaming avsluttet.“), deutsche Polizeiprosa ebenso („Mit guten Nachrichten ins Wochenende“).
- Nur **harmlos-absurd**: Tiere auf Abwegen, Kuriositäten, Missgeschicke ohne Opfer, schräge Ausreden,
  trockene Polizeiformulierungen (Beispiele 5.12.: Trondheim, „litt mye bass“ beim PlayStation-Spielen –
  „Gaming avsluttet.“; Haslach, „Schafbock auf Abwegen“; Maultiere und Esel stoppen den Zugverkehr
  in Zell am Harmersbach; Weihnachtsbaum vom Heidelberger Weihnachtsmarkt geklaut).
- **Nicht**: Gewalt, Waffen, Verletzte, Kinder, Vermisste, psychische Krisen, Sucht und Elend – nach
  unten treten ist tabu. Bloße Betrunkenen-Meldungen sind nicht komisch, sondern traurig → weglassen.
  Niemand darf erkennbar sein (keine Namen, keine genauen Adressen).
- Nichts Passendes → Block entfällt still. Breite 1; im Archiv `"ressort": "Polizei kurios"`.

## Natur vor der Tür / Sprachspuren (wechselnd)
Der Platz wechselt sich ab (etwa halbe-halbe, nie mehr als zweimal hintereinander dasselbe):
- **„Natur vor der Tür“** (wie unten beschrieben) oder
- **„Sprachspuren“** (`"rubrik": "Sprachspuren"` im Feld `natur`): Sprachgeschichte,
  Etymologie, Dialekte, Sprachstämme und -verwandtschaft (Deutsch, Norwegisch inkl. Dialekte
  und Nynorsk/Bokmål, Englisch, Skandinavisch, Französisch, Spanisch, Altnordisch, Runen …),
  gern Kurioses – **und** wie Forschung/KI alte Schriften entziffert (z. B. Vesuvius Challenge:
  verkohlte Papyrusrollen aus Herculaneum – nicht Pompeji –, Linear A, Keilschrift, Maya,
  Hieroglyphen). Niveau wie unten: Forschung und Staunen statt Lexikonwissen, mit Quelle.
  Nicht dasselbe Thema wie `spalte4` am selben Tag.

Natur vor der Tür: Ein Vogel, Insekt, Tier, Pilz oder eine Pflanze, die man **jetzt** in Oslo/Groruddalen erleben
kann (Jahreszeit beachten; Lieblinge: Singvögel, Bienen, Schmetterlinge, Blumen). ~100–140 Wörter.
**Niveau: für eine Leserin, die mehr weiß als der Durchschnitt.** Keine Bestimmungsbuch-Banalitäten
(„frisst Sonnenblumenkerne“, „hat einen schwarzen Kopf“). Stattdessen Forschung und Staunen:
- Verhalten, Kognition, Physiologie (z. B. wie Meisen nachts nicht erfrieren – Absenken der
  Körpertemperatur, Fettreserven in Prozent; Dialekte im Gesang; Gedächtnis für Futterverstecke),
- aktuelle Studien und Zahlen (mit Quelle), Populationstrends in Norwegen (Artsdatabanken,
  Norsk rødliste, Hekkefugltaksering), Klimafolgen, Zugwege mit Ringfunden,
- Kulturgeschichte, Namensherkunft (norwegisch/deutsch), Mythologie,
- ein konkreter Tipp, worauf Frauke **genau jetzt** achten kann (Ruf, Uhrzeit, Ort).
Bestimmungsmerkmale höchstens in einem Halbsatz. Nicht zweimal dieselbe Art in 60 Tagen.
Quellen: Fachartikel, Artsdatabanken, Norsk Ornitologisk Forening/BirdLife Norge, Vogelwarten,
Universitäten.

## Rätsel: Buchstabengitter (statt Quiz, seit 4.12.2026)
Frauke will **keine Frage, die erst am nächsten Tag aufgelöst wird**. Stattdessen `raetsel`:
8–12 **deutsche** Wörter (4–11 Buchstaben), die das Gitter (12 × 12, automatisch je Datum)
versteckt: waagerecht, senkrecht, schräg, höchstens zwei rückwärts. Ä/Ö/Ü/ß setzt die Druckerei
als AE/OE/UE/SS. Die Wortliste steht unter dem Gitter, also braucht es keine Auflösung.
**Wörter aus der heutigen Ausgabe** (Aufmacher, Heute ist …, Wort des Tages, Comic) –
Frauke liebt die Querbezüge (3.12.). Gern ein, zwei schöne Wörter (Raureif, Lebkuchen).
`text`: ein kurzer Satz zur Einleitung (z. B. „Zehn Wörter aus dieser Ausgabe haben sich versteckt.“).
Breite 1; das Gitter ist ~60 mm hoch.

## Jenseits des Messbaren
Nur wenn es Neues gibt (siehe `themen.md`). Berichte, **was gesagt oder angekündigt wurde**,
mit Quelle – nicht als Tatsache über die Welt. Keine belehrende Einordnung (Frauke weiß, was Channeling ist).

## Comic: „Frau Früh“ – Satire
Du schreibst nur die **Idee**; gezeichnet wird beim Druck von Gemini (Figurenvorlage
`profil/Frau_Fruh.png`, Stilvorlagen `profil/stil/*`, Stil fest in `tools/bilder.py`).

**Ton: satirisch, frech, gern provokativ** – wie eine gute Zeitungskarikatur, nicht wie ein
Kinderbuch. Frauke will lachen *und* ertappt werden. **Nicht** niedlich, nicht harmlos, keine
Katzen-auf-Tastatur-Witze, keine Pointe, die man kommen sieht.
- **Ziele der Satire** (nach unten treten ist tabu, nach oben und zur Seite erlaubt):
  Tech- und KI-Hype (auch über Claude selbst), Selbstoptimierung, Wellness- und Achtsamkeits-
  industrie, Bürokratie (NAV, Skatteetaten, deutsche Ämter), norwegische und deutsche
  Eigenheiten (Janteloven, Dugnad, Hytte-Kult, deutsche Pünktlichkeit und Mülltrennung),
  Wissenschaftsmeldungen, die zu viel versprechen, Esoterik **und** Skeptiker-Hochmut,
  Excel-Kontrollwahn, Social Media, Klimaheuchelei, Konsum, die Zeitung selbst.
- **Mechanik**: Fallhöhe und Bruch. Panel 1 baut eine Erwartung auf, Panel 2 verschärft,
  **Panel 3 kippt** – Ironie, Absurdität, entlarvende Wahrheit, schwarzer Humor erlaubt.
  Am besten mit Bezug zu einer **Meldung der heutigen Ausgabe** (der Comic kommentiert das Blatt).
- Frau Früh darf scheitern, sich blamieren, recht haben, wo alle anderen irren, oder selbst die
  Heuchlerin sein (Selbstironie!). Lily ist zynisch, nicht süß – höchstens als Kommentatorin.
- Grenzen: keine Herabwürdigung von Gruppen, keine realen Privatpersonen; Politiker-Witze ohne
  Krieg/Trump (Statut).
- Prüffrage: Würde eine Redaktion wie Titanic oder Morgenbladets Satireseite das drucken –
  und würde Frauke grinsen? Wenn nein: neue Idee.

Drei Panels:
- `bild`: **englische** Szenenbeschreibung, konkret zeichenbar (Ort, Haltung, Mimik, Requisiten),
  höchstens 2 Figuren pro Panel, **keine Schrift im Bild**.
- `text`: deutsche Zeile unter dem Panel (max. ~14 Wörter, Dialog oder Erzähler). Die Pointe
  steht in Panel 3 – kurz, trocken, scharf.

**Figurenbibel Frau Früh** (Fraukes Alter Ego, freundlich überzeichnet; Aussehen laut `profil/Frau_Fruh.png`: rundes Gesicht, rote Bäckchen, wilde sandblonde Haare, dünne Strichärmchen, schlichtes weißes Kleid, Sandalen):
mittleren Alters, aber jugendlich; lustig, verschroben, etwas chaotisch, lebt gern in ihrer
eigenen Welt; liebevoll und umsorgend. Sie grübelt, lacht, weint, freut sich, wundert sich,
singt, pfeift, tanzt, ärgert sich. Arbeitet am Computer, liebt Excel-Tabellen – und hasst sie.
Chattet mit Freundinnen. Lebt in mehreren Sprachen (Norwegisch, Deutsch, Englisch, manchmal
Spanisch und Französisch). Liebt ihren Morgenkaffee mit Milch, ihre Waldkatze **Lily**
(Norwegische Waldkatze), die Natur: Singvögel, Bienen, Schmetterlinge, Blumen.
Weitere Requisiten: Chilipflanzen auf der Fensterbank, Skizzenbuch und Stifte, die T-bane 5,
Ammerud im Wechsel der Jahreszeiten.

Frau Frühs Eigenheiten (Excel-Hassliebe, Sprachsalat, Weltfremdheit) sind Werkzeuge der Satire,
nicht der Witz selbst. Abwechslung: nicht zweimal hintereinander dasselbe Ziel oder Motiv
(im Archiv nachsehen).

## Format `ausgabe/<datum>.json`
```json
{
  "datum": "2026-11-29",
  "ausgabe_nr": 1,
  "aufmacher": {"ressort": "Forschung & Entdeckung", "titel": "…", "unterzeile": "…", "breite": 3,
                "text_html": "<p>…</p><p>…</p>",
                "infobox": {"titel": "Kurz erklärt", "text_html": "<p>…</p>"},
                "quellen": [{"name": "Nature", "url": "https://…"}]},
  "artikel": [{"ressort": "…", "titel": "…", "text_html": "<p>…</p>", "breite": 2,
               "quellen": [{"name": "…", "url": "…"}], "update_zu": null},
              {"…": "…", "seite": 2}],
  "termine": {"titel": "Oslo erleben", "eintraege": [
               {"was": "…", "wann": "Sa 6.12., 11–15 Uhr", "wo": "…", "info": "Eintritt frei", "quelle": "domain.no"}]},
  "tag_des": {"titel": "Tag des …", "text": "…", "quelle": "…"},
  "gute_nachricht": {"titel": "…", "text": "…", "quelle": "…", "breite": 1},
  "spekulation": {"titel": "…", "text_html": "<p>…</p>",
                  "quellen": [{"name": "…", "url": "…"}]},
  "spalte4": {"kopf": "Wort des Tages", "titel": "…", "text": "…", "quelle": "DWDS"},
  "natur": {"rubrik": "Natur vor der Tür | Sprachspuren", "titel": "Die Blaumeise", "text_html": "<p>…</p>", "quellen": [{"name": "…", "url": "…"}], "breite": 1},
  "ki_kompakt": {"meldungen": [{"titel": "30.11. Anthropic:", "text": "…", "quelle": "The Next Web"}],
                 "hinweis": "nur wenn Anthropic/Claude Thema ist", "breite": 1},
  "politiloggen": {"meldungen": [{"titel": "Trondheim:", "text": "… „Gaming avsluttet.“", "quelle": "Politiloggen"},
                                {"titel": "Haslach:", "text": "…", "quelle": "Polizei Offenburg"}], "breite": 1},
  "kurz": {"meldungen": [{"titel": "Oslo:", "text": "…", "quelle": "NRK"}], "breite": 1},
  "raetsel": {"titel": "Buchstabengitter", "text": "Zehn Wörter aus dieser Ausgabe haben sich versteckt.",
              "woerter": ["Dominostein", "Mondstaub", "Kartoffel", "…"], "breite": 1},
  "zitat": {"text": "…", "autor": "…"},
  "comic": {"titel": "Frau Früh",
            "panels": [{"bild": "Frau Früh on the snowy Ammerud metro platform, …", "text": "…"},
                       {"bild": "…", "text": "…"}, {"bild": "…", "text": "…"}]},
  "notiz": "optional: ein Satz der Redaktion, z. B. Korrektur"
}
```
Felder ohne Inhalt weglassen. `ausgabe_nr` = Anzahl `*.json` in `ausgabe/` + 1.
In `text_html` nur `<p>`, `<b>`, `<i>`.
