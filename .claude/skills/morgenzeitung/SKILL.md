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
   - `profil/stil.md` – **das Stilblatt (Spiegel.de-Ton), verbindlich für jeden Satz**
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
   - **Websuche nur** für: Oslo-Termine (kommende 1–7 Tage; freitags ausführlich fürs Wochenende, siehe Wochenplan),
     Kunstkurse (siehe „Kunstkurse in Oslo erleben“, etwa zweimal pro Woche kurz suchen),
     Jenseits des Messbaren, Tag des …, Spalte 4 (Heute vor … / Wort des Tages / Kurios),
     Sprachspuren, Garten in der Saison – und wenn ein Ressort in der Lage leer ist oder die Lage fehlt.
   - **Heute ist …**: zuerst `python3 tools/kuriose_tage.py <datum>` (Liste von kuriose-feiertage.de).
   - **Polizei-Sammlung (jeden Tag, Pflicht)**: `politiloggen` und `blaulicht_de` in der Lage durchsehen; was die
     Messlatte im Abschnitt „Polizei kurios“ wirklich erfüllt, an `archiv/polizei_sammlung.jsonl` anhängen
     (meist 0–1 Einträge). Bis 11.12. war die Datei leer – ohne Sammeln gibt es montags nichts.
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
7. Schreiben (Format unten), im Ton von `profil/stil.md`.
7a. **Schlussredaktion mit frischem Blick (Pflicht, seit 11.12.2026).** Wer schreibt, übersieht die eigenen
   Schwächen – Frauke fand trotz Regeln an drei Tagen hintereinander unverständliche Sätze. Darum prüft eine
   **zweite, unabhängige Instanz**: Starte mit dem Agent-Werkzeug einen Unteragenten (general-purpose) mit diesem Auftrag:
   > Du bist Schlussredakteurin bei Spiegel.de. Lies `profil/stil.md` und dann `ausgabe/<datum>.json`.
   > Prüfe JEDEN Text (titel, unterzeile, text_html, text, infobox, kurz/ki_kompakt/politiloggen-Meldungen,
   > spalte4, tag_des, gute_nachricht, natur, lernecke, Comic-Zeilen) auf: unvollständige oder holprige Sätze,
   > Telegrammstil, unerklärte Fachwörter/Kürzel/Namen, Zahlen ohne Vergleich, Hauptwort-Klumpen, fehlenden
   > Zusammenhang („Worum geht es? Warum interessant?“). Schreibe jeden beanstandeten Text neu im Spiegel-Ton –
   > **ohne neue Fakten zu erfinden**, nur mit dem, was im Text steht (fehlt Wissen, lieber kürzen).
   > Bewerte außerdem den Comic: Ist er ohne Vorwissen verständlich? Ist klar, wer spricht? Ist er lustig
   > (Schulnote 1–6)? Bei Note schlechter als 2: sag, warum, und schlage zwei bessere Ideen vor.
   > Schreib die Verbesserungen direkt in die Datei und antworte mit einer kurzen Liste, was du geändert hast.
   Gibt es kein Agent-Werkzeug: selbst machen, aber getrennt vom Schreiben – `profil/stil.md` neu lesen, dann
   jeden Text einzeln durchgehen und in `notiz_redaktion` vermerken „Schlussredaktion ohne Unteragent“.
   Danach die Änderungen ansehen (Fakten noch korrekt?) und beim Comic eine der besseren Ideen nehmen, falls
   die Note schlechter als 2 war. Dann **Probesatz**:
   `python3 tools/fakten.py --datum <datum> > /tmp/fakten.json || cp beispiel/fakten.json /tmp/fakten.json`
   `python3 tools/build.py --pdf --fakten /tmp/fakten.json --datum <datum>`
   (Mit **echten** Fakten: Wetter mit Glätte und Aussichten ist oft deutlich höher als in den Beispieldaten.
   14.12.2026 lief Seite 1 deshalb im Druck über und KI kompakt brach mitten im Satz ab. Nur wenn
   `fakten.py` scheitert, Beispieldaten – dann 10 mm Reserve auf Seite 1 lassen. Comic = Platzhalter.)
   Meldet der Bericht „verkleinert“ oder „WARNUNG … abgeschnitten“: kürzen, bis beides verschwindet.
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

## Wochenplan (Stand 8.12.2026, Wunsch von Frauke)
- **Montag**: „Polizei kurios – die Woche“ (Seite 2, siehe unten).
- **Freitag**: **Wochenendtipps erweitert** – „Oslo erleben“ mit 6–9 Einträgen für Fr–So, Breite 2,
  **Oslo und Umgebung** (auch Bærum, Lillestrøm, Drøbak, Nordmarka/Østmarka, Hadeland Glassverk, Kistefos,
  Henie Onstad, Fredrikstad). Mischung: Kunst/Ausstellung, Musik, Markt/Weihnachtsmarkt, Natur/Ausflug.
  Mit Zeit, Ort, Preis, Anreise mit Ruter wenn außerhalb. Dafür an anderen Stellen kürzen.
- **Samstag**: **Mehr Kunst und Stoff zum Sinnieren** – statt Tagesnachrichten-Tempo ein ruhigeres Blatt:
  ein Kunst-Artikel (Künstlerin/Künstler, Werk, Ausstellung, Kunstgeschichte-Kurioses) und ein
  **„Zum Weiterdenken“**-Stück (Breite 2–3, ~250–350 Wörter): eine offene Frage aus Wissenschaft,
  Philosophie, Sprache oder Kunst, die man am Wochenende weiterverfolgen kann – mit 2–3 Tipps
  „Wer tiefer graben will“ (Buch, Podcast, Ausstellung, Artikel, mit Quelle). Kurz notiert darf kürzer sein.
- **Sonntag**: **Lernecke Kunstgeschichte** (chronologischer Kurs, siehe „Kunst“) – von Frauke bestätigt.
- **Samstag und Sonntag: Rätselreihe** (seit 20.12.2026 – „gerade am WE ist mehr Zeit, eher mehr als weniger
  aktivierende Unterhaltung“): eine volle Zeile aus drei Dritteln: **Wochenend-Quiz** (`wochenquiz`) +
  **Buchstabengitter** (`raetsel`) + **Sudoku** (kommt am Wochenende automatisch). Dafür Kurz notiert, Oslo erleben,
  Natur/Sprachspuren kürzen oder weglassen. Sonntags ist Seite 2 = Lernecke + Rätselreihe + Comic;
  der Rest geht auf Seite 1 oder entfällt.
- Alle anderen Rubriken laufen wie gewohnt.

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
  Rätsel (1, Buchstabengitter – **jeden Tag Pflicht, nie zum Platzsparen streichen**; 20.12. fehlte es), Oslo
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
**Rückmeldung 7.12.2026:** Der Artikel über Radfahren nach einer durchwachten Nacht war „interessant, aber
extrem schlecht und unverständlich geschrieben“, der über Fusionsplasma „uninteressant oder unverständlich“.
Was falsch war: Telegrammstil, drei Fakten pro Satz, Fachwörter ohne Erklärung („L-/H-Modus“, „SPARC“),
Zahlen ohne Maßstab („43 Megawatt, geplant 73“), abstrakte Sätze („Schlaf stelle die Speicherkapazität
wieder her, Bewegung steigere die Effizienz der restlichen“), und das Schema „So war es bisher:/Das ist neu:“
als Etikett vor jedem Absatz. **Das Schema ist ein Denkgerüst, kein Textbaustein – die Etiketten nicht mehr drucken.**

So schreiben (Vorbild: guter Wissenschaftsjournalismus, z. B. ZEIT Wissen, Spektrum, NRK Viten):
1. **Einstieg mit etwas Greifbarem**: eine Szene, eine Frage, ein Vergleich aus dem Alltag
   („Wer nach einer schlaflosen Nacht zur Arbeit radelt, merkt sich vielleicht mehr als gedacht.“).
2. **Ein Gedanke pro Satz.** Sätze mit höchstens ~20 Wörtern, keine Klammer-Einschübe, keine Semikolon-Ketten.
3. **Erklären, nicht aufzählen**: Was haben die Forschenden *gemacht* – Schritt für Schritt, wie eine kleine
   Geschichte (Wer? Was genau? Was kam heraus?). Dann: Warum ist das überraschend?
4. **Jedes Fachwort übersetzen** oder weglassen. Abkürzungen (ITER, SPARC, PNAS) nur, wenn nötig – und dann erklärt.
5. **Zahlen brauchen einen Maßstab**: „22 Prozent mehr – etwa so viel wie nach anderthalb Stunden Mittagsschlaf“.
   Höchstens zwei, drei Zahlen pro Artikel.
6. **Grenzen** in einem normalen Satz am Ende („Die Studie war klein: 54 junge, gesunde Leute.“).
7. Lieber **ein Thema weglassen** als es ungenießbar zu verdichten. Lässt sich ein Thema nicht in Alltagssprache
   erklären (Plasmaphysik-Detail), ist es keins für dieses Blatt.
**Prüffrage**: Könnte Frauke den Artikel beim Kaffee einer Freundin nacherzählen – ohne nachzuschlagen?
Wenn `profil/stil.md` existiert (Fraukes Lieblingstexte/-stile), hat sie Vorrang.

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
  2. Sonst **„Wort des Tages“** – aber **nur, wenn das Wort eine Überraschung hat**: falsche Freunde,
     verrückte Wanderwege, ein Wort, das heute das Gegenteil bedeutet, eine absurde Verwandtschaft
     (deutsch, norwegisch, englisch, skandinavisch, französisch, spanisch). **Nicht** ein Wort, nur weil
     der Tag so heißt: „Krippe“ zum Tag der Krippe war „ziemlich langweilig“ (7.12.). Prüffrage: Würde
     Frauke „Ach was!“ sagen? Quelle: DWDS, Kluge, naob.no, Bokmålsordboka, Etymonline.
     **Nie am selben Tag wie „Sprachspuren“** – die ähneln sich zu sehr (7.12.). An Sprachspuren-Tagen
     ist Spalte 4 „Heute vor …“ oder „Kurios“.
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


### Kurzmeldungen verständlich schreiben (gilt für KI kompakt, Kurz notiert, Polizei kurios)
Rückmeldung 10.12.2026 zu „9.12. OpenAI: ChatGPT beendet Gespräche mit beharrlicher Gewaltfixierung. Konten mit dem
Schutz sandten laut OpenAI etwa 43 Prozent weniger riskante Nachrichten.“ → „völlig unverständlich, ich habe keine
Ahnung, worum es sich hier dreht“. Fehler: Nominalstil („Gewaltfixierung“), Insider-Begriffe („Konten mit dem Schutz“),
kein Was/Warum, eine Zahl ohne Bezug.
So soll es klingen:
> **ChatGPT greift bei Gewaltfantasien ein.** Spricht jemand im Chat immer wieder auffällig davon, anderen etwas
> anzutun, warnt ChatGPT jetzt, beendet notfalls das Gespräch oder sperrt das Konto vorübergehend. Nach OpenAIs
> eigenen Zahlen schrieben Betroffene danach deutlich weniger solche Nachrichten. (OpenAI, The Verge)
Regeln:
- Jede Meldung beantwortet in Alltagssprache: **Was ist passiert? Was heißt das für normale Leute?**
  Lieber 3 verständliche Meldungen als 5 gepresste; bis ~50 Wörter sind erlaubt.
- **Fetter Satzanfang = die Nachricht in Klartext** („ChatGPT greift bei Gewaltfantasien ein.“), nicht „9.12. OpenAI:“.
  Das Datum, falls nötig, in den Text („am Dienstag“).
- Verben statt Hauptwörter-Ketten; keine Produkt- und Firmennamen ohne Erklärung („Nano Banana 3, Googles Bild-KI“,
  „Epoch AI, ein Forschungsinstitut, das KI-Fortschritt misst“). Behördenkürzel ausschreiben oder weglassen.
- Zahlen nur, wenn klar ist, **wovon** und **verglichen womit** – sonst weglassen.
- Zweites Negativbeispiel (10.12.): „Dinosaurier: Fleischfresser schnitten mit gezogenem Zahn leichter: Ein Nachbau
  brauchte schräg gezogen 14 statt 21,4 Newton.“ Besser: „**Raubsaurier aßen wie mit dem Steakmesser.** Sie bissen
  wohl nicht einfach zu, sondern zogen ihre gebogenen, gezackten Zähne nach hinten durchs Fleisch. Im Versuch
  kostete das ein Drittel weniger Kraft.“ (Newton-Werte sagen Laien nichts → „ein Drittel weniger Kraft“.)
- Vor dem Abgeben jede Meldung einmal laut „vorlesen“: Würde jemand ohne Vorwissen verstehen, worum es geht?
  Wenn nein: umschreiben oder streichen.
## Polizei kurios – Wochenrückblick (montags, seit 8.12.2026)
Frauke will „die dümmsten Neuigkeiten“ von der Polizei – **Oslo/Norwegen und Deutschland** –, aber **nicht
täglich** (7.12.: „ein Hund lief frei? Himmel, bitte nicht!“). Darum: sammeln und **einmal pro Woche** die besten.
- **Täglich sammeln** (auch am Montag für die nächste Woche): Rohstoff in `lage/heute.json` → `"politiloggen"` (Norwegen, Oslo zuerst)
  und `"blaulicht_de"` (presseportal.de, vorgefiltert, nur Anriss → Meldung öffnen). Nur, was **wirklich**
  komisch ist, mit einer Zeile an `archiv/polizei_sammlung.jsonl` anhängen:
  `{"datum":"…","ort":"…","land":"NO|DE","text":"1–2 Sätze, deutsch, Pointe/Originalzitat","quelle":"…","link":"…"}`.
  An den meisten Tagen kommt **nichts** dazu – das ist richtig so.
- **Montags drucken** (Frauke teilt den Quatsch gern mit Kollegen): aus der Sammlung der letzten 7 Tage
  die **3–5 besten** als Block `politiloggen`
  (`"titel": "Polizei kurios – die Woche"`, Breite 1 oder 2, Seite 2). Gedruckte Einträge in der Sammlung
  mit `"gedruckt": "<datum>"` markieren. An anderen Tagen **kein** Block.
- **Messlatte**: absurd, überraschend, Situationskomik oder unfreiwillig komische Polizeiprosa – z. B.
  „Gaming avsluttet.“ (Bass beim PlayStation-Spielen), Einbrecher stehlen nur Toilettenpapier, Maultiere und
  Esel stoppen den Zugverkehr. **Nicht**: Hund entlaufen, Tier auf der Straße, Betrunkener findet nicht heim,
  gestohlener Gegenstand ohne Pointe. Prüffrage: Würde man es am Abendbrottisch vorlesen?
- **Tabu** wie immer: Gewalt, Waffen, Verletzte, Kinder, Vermisste, psychische Krisen, Sucht und Elend –
  nach unten treten ist tabu. Niemand darf erkennbar sein.

## Kunst (seit 7.12.2026)
Frauke mag **Kunst und Künstler** (gelobt: Monets 100. Todestag am 5.12.) → Ressort „Kunst & Künstler“ (★★, siehe
`themen.md`): Jubiläen, Ausstellungen (Oslo zuerst), Entdeckungen, Restaurierung, Fälschungen, Kunstraub-Kurioses.
Auch in Spalte 4 („Heute vor …“) und im Comic willkommen.

**Lernecke Kunstgeschichte** (Feld `lernecke`, **sonntags**, Seite 2, Breite 3, ~200 Wörter Text): ein Kurs in
Folgen – **jede Folge eine Epoche**, chronologisch nach `KUNSTKURS` in `tools/build.py`: Höhlenmalerei (Folge 1),
Antike (2), Mittelalter/Gotik (3), Renaissance, Barock, Romantik, Realismus, Impressionismus, Expressionismus, Moderne,
Gegenwart. Norwegische Kunst immer mit einbauen (Tidemand & Gude, Dahl, Astrup, Sohlberg, Munch, Hannah Ryggen).

**Rückmeldung 20.12.2026** (Folge 2, Laokoon): „Es steht nirgends, welche Epoche dran ist. Der Text ist seltsam
nichtssagend – ich verstehe nicht, was hier gewählt ist und was ich lernen soll. Anekdoten? Oder etwas Typisches?“
Daher gilt: **Lernziel = die Epoche erkennen.** Das Werk ist nur das Beispiel dafür.
- `epoche`: `{"name": "Antike", "zeit": "ca. 800 v. Chr. bis 400 n. Chr.", "ort": "Griechenland und Rom"}` –
  `name` genau wie in `KUNSTKURS`, dann wird er im **Zeitstrahl** über der Überschrift hervorgehoben.
- `merkmale`: **drei** kurze Punkte „Typisch“ – woran man die Epoche erkennt (erscheinen im Steckbrief-Kasten).
- **Werkwahl**: das *typischste* Beispiel, an dem man die Merkmale sehen kann – kein Kuriosum, keine Randfigur.
  Ist es eine Spätform (z. B. Hellenismus), das ausdrücklich sagen.
- `titel`: sagt, worum es geht (z. B. „Der perfekte Körper lernt leiden“), nicht „Kunstgeschichte in Folgen: …“.
- `text_html` in dieser Reihenfolge (fette Einstiege erlaubt, weil Lernformat):
  - **Die Epoche:** wann, wo, was war das große Thema, was war neu gegenüber vorher (3–4 Sätze).
  - **Das Beispiel:** welches Werk, und *warum es typisch ist* – Merkmal für Merkmal.
  - **Hinschauen:** den Blick führen – wo im Bild sieht man welches Merkmal?
  - **Die Geschichte dazu:** höchstens eine Anekdote, und nur, wenn sie etwas über die Epoche zeigt.
  - **Zum Merken:** ein Satz über die **Epoche** (nicht über das Werk), z. B. „Antike = der perfekte Körper in Stein.“
  - **Nächste Woche:** die nächste Epoche mit einer neugierig machenden Frage.
  - Optional **Selbst sehen:** wo in Oslo (Nasjonalmuseet, MUNCH, Astrup Fearnley) – nur geprüfte Angaben.
- **Bild**: `"bild": {"url": "https://commons.wikimedia.org/wiki/Special:FilePath/<Datei>?width=600", "nachweis": "Künstler, Titel, Jahr – Museum, gemeinfrei"}`
  – nur gemeinfreie Werke. Die Druckerei setzt es **links**, Steckbrief und Text fließen daneben (kein Bild mitten
  auf der Seite mit Leere daneben – Rückmeldung 20.12.). Hochformat ist ideal.
- Fortlaufende Nummer `"folge"`; im Archiv `"ressort": "Lernecke Kunst"`, damit die Reihe weiterläuft.

## Kunstkurse in „Oslo erleben“ (Frauke, 19.12.2026)
Wenn etwas wirklich Passendes kommt, steht ein Kurs als Eintrag in `termine` – **kein fester Takt**, lieber
gar keiner als ein mittelmäßiger. Etwa zweimal pro Woche gezielt suchen.
- **Sparten**: Malen & Zeichnen (Aquarell, Öl/Acryl, Akt- und Skizzenzeichnen), Druck & Grafik
  (Linolschnitt, Holzschnitt, Radierung, Siebdruck), Textil (Weben, Sticken, Färben), Glas, Fotografie.
  **Keine** Keramik/Töpferei.
- **Formate**: einzelne Workshops (Abend, Wochenendtag), mehrwöchige Kurse, offene Ateliers / Drop-in-Zeichenabende.
- **Ort**: ganz Oslo, mit Ruter gut erreichbar. Nicht außerhalb Oslos.
- **Pflichtangaben**: was man lernt (ein Satz), wann (Datum/Wochentag, Uhrzeit, bei Kursen Zahl der Termine),
  wo, Preis, **Anmeldefrist bzw. „Anmeldung nötig“**, Sprache des Kurses (norsk/englisch), QR-Code zur Anmeldeseite.
- **Rechtzeitig**: Kurse mit Anmeldung 1–4 Wochen vorher bringen, Drop-in für die kommenden 7 Tage.
- **Wo suchen** (Angebote immer auf der Seite des Anbieters prüfen, nichts erfinden): Museen und Kunsthallen
  (Nasjonalmuseet, MUNCH, Kunstnernes Hus, Oslo Kunstforening – Workshops/Tegneverksted), Folkeuniversitetet,
  Kulturhäuser und Bibliotheken (Deichman), Kunstschulen und Druckwerkstätten in Oslo, Volkshochschul-Ähnliches
  (kurs.no u. Ä.).
- Ein Kurs nicht zweimal innerhalb von 30 Tagen (Archiv prüfen).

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

Natur vor der Tür: etwas aus der Natur, das man **jetzt** in Oslo/Groruddalen erleben kann. ~100–140 Wörter.
**Abwechslung ist Pflicht** (Frauke 19.12.2026: „Immer nur Vögel ist eintönig“ – 4.–19.12. kamen nur Vögel,
der Seidenschwanz dreimal). Reihum aus diesen Feldern, **höchstens jede dritte Folge ein Vogel**; vorher im
Archiv die letzten 5 Folgen ansehen und ein anderes Feld nehmen:
- Säugetiere (Elch, Fuchs, Eichhörnchen, Hase im Winterfell, Fledermaus im Winterquartier, Spuren im Schnee),
- Insekten & Kleintiere im Winter (Schneeflöhe/Springschwänze, Frostspanner, überwinternde Marienkäfer,
  Wasserinsekten unterm Eis, Zecken), im Sommer Bienen, Schmetterlinge,
- Pilze, Flechten, Moose (Baumflechten als Luftanzeiger, Winterpilze wie Samtfußrübling, Schleimpilze),
- Bäume & Pflanzen (Knospen, Fichte vs. Kiefer, Wintergrüne, Frostschutz in Zellen, Blumen im Frühjahr),
- Himmel & Wetter (Polarlicht, Sternbilder, Mondphasen, Eisblumen, Raureif, Schneekristalle, Halos, Dämmerung),
- Wasser & Landschaft (Eis auf Alna und Østensjøvannet, Seesediment, Quartärgeologie, Findlinge, Moore),
- Vögel (Lieblinge: Singvögel) – siehe oben, nicht öfter.
**Niveau: für eine Leserin, die mehr weiß als der Durchschnitt.** Keine Bestimmungsbuch-Banalitäten
(„frisst Sonnenblumenkerne“, „hat einen schwarzen Kopf“). Stattdessen Forschung und Staunen:
- Verhalten, Kognition, Physiologie (z. B. wie Meisen nachts nicht erfrieren – Absenken der
  Körpertemperatur, Fettreserven in Prozent; Dialekte im Gesang; Gedächtnis für Futterverstecke),
- aktuelle Studien und Zahlen (mit Quelle), Populationstrends in Norwegen (Artsdatabanken,
  Norsk rødliste, Hekkefugltaksering), Klimafolgen, Zugwege mit Ringfunden,
- Kulturgeschichte, Namensherkunft (norwegisch/deutsch), Mythologie,
- ein konkreter Tipp, worauf Frauke **genau jetzt** achten kann (Ruf, Uhrzeit, Ort).
Bestimmungsmerkmale höchstens in einem Halbsatz. Nicht zweimal dieselbe Art/dasselbe Thema in 60 Tagen
(auch bei Sprachspuren: „Jul“ kam am 3. und 18.12. – das darf nicht passieren).
Quellen: Fachartikel, Artsdatabanken, Norsk Ornitologisk Forening/BirdLife Norge, Vogelwarten,
Universitäten, MET/yr (Himmel, Wetter), NGU (Geologie), Naturhistorisk museum Oslo.

## Rätsel (jeden Tag; am Wochenende Rätselreihe)
**Jeden Tag** ein Buchstabengitter – auch wenn es eng wird (20.12. fehlte es; Frauke vermisste es sofort).
Am **Wochenende** zusätzlich **Wochenend-Quiz** und **Sudoku** (siehe Wochenplan).

**Wochenend-Quiz** (`wochenquiz`, Sa + So, Breite 1): 4–5 Fragen mit je 3 Antworten, **Auflösung steht kopfüber
im selben Kasten** (die Druckerei setzt sie) – also keine Auflösung am nächsten Tag (Rückmeldung 3.12.).
Fragen zu Meldungen der **ganzen Woche** (Archiv `archiv/meldungen.jsonl`), gern skurril, eine Schätzfrage,
falsche Antworten plausibel. `richtig` = Index der richtigen Antwort, `erklaerung` optional (wenige Wörter).

**Sudoku**: kommt Sa + So automatisch (`tools/build.py` `sudoku`, mittelschwer, Auflösung winzig kopfüber).
Anders: `"sudoku": {"stufe": "leicht|mittel|schwer"}`; an einem Wochenendtag weglassen: `"sudoku": false`.
An Werktagen nur auf ausdrücklichen Wunsch.

### Buchstabengitter (statt Quiz, seit 4.12.2026)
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

## Comic – schwarzer, absurder Humor (neu gefasst 28.12.2026)
Du schreibst nur die **Idee**; gezeichnet wird beim Druck von Gemini (Stil fest in `tools/bilder.py`,
Figurenvorlage `profil/Frau_Fruh.png` nur, wenn Frau Früh in der Szene vorkommt).

**Fraukes Maßstab** (28.12., nach Wochen mit „schlecht, unlustig, langweilig, doof“): Sie mag
**„Nicht lustig“ (Joscha Sauer), „The Far Side“ (Gary Larson), „Das kleine Arschloch“ (Walter Moers)**.
Das ist die Messlatte, nicht Snoopy, nicht Garfield, keine Familien-Sitcom. Deren Figuren, Szenen
oder Gags **nie nachbauen** – nur die Art von Humor treffen:
- **Absurde Prämisse, todernst gespielt** (Far Side): Tiere, Höhlenmenschen, Wissenschaftler, Aliens,
  Gegenstände benehmen sich wie Menschen in einer völlig normalen Lage – nur dass sie Kühe sind.
  Der Witz ist der **Perspektivwechsel**: die Welt aus Sicht des Bärtierchens, der Laborratte, des Elchs,
  des Schneemanns.
- **Schwarz und morbid** (Nicht lustig): Tod, Fressen und Gefressenwerden, Pech, Wissenschaft, die
  schiefgeht, Unglück, das alle gelassen nehmen. Lakonisch, nie erklärend.
- **Frech, respektlos, Tabubruch** (Kleines Arschloch): darf derb sein, Körperliches, Peinliches,
  scheinheilige Erwachsene vorgeführt. Gemein **nach oben** (Konzerne, Behörden, Gurus, Heuchler,
  Hype), nie gegen Schwächere oder Gruppen.
- **Mechaniken, die tragen**: Redewendung wörtlich genommen · der Moment kurz *vor* oder *nach*
  dem Unglück („Das war's dann wohl mit dem Erbe“) · falsche Figur am richtigen Ort · banale Sorge
  angesichts der Katastrophe · Expertenhochmut, der gleich bestraft wird · Natur schlägt zurück.

**Format**
- **Standard: Einzelbild mit einer Bildunterschrift** (`panels` mit genau **einem** Eintrag). Die
  Bildunterschrift ist entweder ein trockener Satz einer Figur (Sprecher nennen) oder eine lakonische
  Erzählerzeile. Max. ~20 Wörter. Etwa 2 von 3 Tagen.
- Drei Panels nur, wenn der Witz **Timing** braucht (Aufbau – Pause – Absturz); dann ist das dritte
  Bild der Absturz, nicht ein Kommentar.
- **Frau Früh ist keine Pflicht.** Höchstens jeden zweiten Tag; wenn sie auftritt, ist sie Opfer,
  Täterin oder Heuchlerin, nicht die liebe Tante. **Lily** höchstens 1× pro Woche – und **nie** mehr als
  die Katze mit dem schlauen Schlusssatz (dieses Muster lief vom 19. bis 28.12. fast täglich und ist
  verbraucht). Ebenso verbraucht: Excel-Tabelle als Pointe, „Frau Früh will es der Meldung nachmachen
  und scheitert“, Gegenstände, die Lily kaputt macht.
- Bezug zur Ausgabe gern (Querbezüge), aber nur, wenn der Witz **ohne Artikel** zündet. Meist ist eine
  Meldung nur der **Anlass**: z. B. Studie über Meisen → Szene unter Meisen, nicht Frau Früh liest Studie.

**Arbeitsweise (Pflicht)**
1. **Zehn** Prämissen in je einer Zeile notieren (in `notiz_redaktion`). Die ersten drei sind fast immer
   die naheliegenden – streichen.
2. Für die besten zwei: Bild in einem Satz + Unterschrift. **Witzprobe**: Lacht man über das Bild
   allein schon halb? Gibt es eine Überraschung, die man nicht kommen sah? Ist es ein bisschen
   gemein oder eklig oder traurig-komisch? Wenn alles „nett“ ist: verwerfen.
3. Prüffrage: Hätte das in „Nicht lustig“, in einer Far-Side-Sammlung oder bei Titanic stehen können?
   Nein → neue Idee.
4. Die Schlussredaktion (7a) benotet; schlechter als 2 → ihre bessere Idee nehmen.

**Beispiele für die Richtung** (eigene Ideen, nicht noch einmal verwenden):
- Zwei Bärtierchen in einer Petrischale im Gefrierfach eines Labors, eines guckt auf die Uhr an der
  Wand. Unterschrift: „Der Doktorand, der uns eingefroren hat, ist jetzt emeritiert. Noch zwei, dann
  sind wir durch.“
- Ein Elch steht nachts auf der Straße vor einem Auto mit Fernlicht, neben ihm ein zweiter Elch mit
  Klemmbrett. „Gut. Und jetzt nochmal mit Gefühl – du siehst das Licht zum ersten Mal.“
- Ein Schneemann im Tauwetter beim Arzt, eine Pfütze unter dem Stuhl. Arzt: „Ich will ehrlich sein:
  Sie sollten Ihre Angelegenheiten bis Donnerstag regeln.“
- Ein Achtsamkeits-Guru auf einer Yogamatte, alle Schüler in Lotus-Haltung, einer davon ist ein Wolf,
  der sich die Lippen leckt. „Und nun spürt jeder in sich hinein, was er wirklich braucht.“

Grenzen bleiben: keine realen Privatpersonen, kein Krieg/Trump (Statut), nichts, was eine Gruppe
herabwürdigt.

Felder:
- `bild`: **englische** Szenenbeschreibung, konkret zeichenbar (Ort, Figuren, Haltung, Mimik,
  Requisiten, *was komisch ist* muss sichtbar sein), höchstens 3 Figuren, **keine Schrift im Bild**.
  Kommt Frau Früh vor, „Frau Früh“ wörtlich in `bild` schreiben (dann wird ihre Vorlage mitgeschickt).
- `text`: deutsche Bildunterschrift (Einzelbild max. ~20 Wörter, bei drei Panels je max. ~14).
- `titel`: kurzer Rubrikname über dem Comic, z. B. „Frau Früh“ oder „Aus der Tiefe des Gefrierfachs“ –
  bei Einzelbildern ohne Frau Früh **nicht** „Frau Früh“.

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
nicht der Witz selbst – und nicht täglich. Abwechslung: nicht zweimal hintereinander dasselbe Ziel oder Motiv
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
  "lernecke": {"folge": 2, "titel": "Der perfekte Körper lernt leiden",
               "epoche": {"name": "Antike", "zeit": "ca. 800 v. Chr. bis 400 n. Chr.", "ort": "Griechenland und Rom"},
               "merkmale": ["Der Mensch im Mittelpunkt: idealer Athletenkörper", "Vor allem Stein und Bronze", "Spätphase: Bewegung und Gefühl"],
               "text_html": "<p><b>Die Epoche:</b> …</p><p><b>Das Beispiel:</b> …</p><p><b>Hinschauen:</b> …</p>…",
               "bild": {"url": "https://commons.wikimedia.org/wiki/Special:FilePath/…?width=600", "nachweis": "…"}, "quellen": [{"name": "…", "url": "…"}], "breite": 3},
  "politiloggen": {"titel": "Polizei kurios – die Woche", "meldungen": [{"titel": "Trondheim:", "text": "… „Gaming avsluttet.“", "quelle": "Politiloggen"},
                                {"titel": "Haslach:", "text": "…", "quelle": "Polizei Offenburg"}], "breite": 1},
  "kurz": {"meldungen": [{"titel": "Oslo:", "text": "…", "quelle": "NRK"}], "breite": 1},
  "raetsel": {"titel": "Buchstabengitter", "text": "Zehn Wörter aus dieser Ausgabe haben sich versteckt.",
              "woerter": ["Dominostein", "Mondstaub", "Kartoffel", "…"], "breite": 1},
  "wochenquiz": {"titel": "Wochenend-Quiz", "text": "Alles stand diese Woche im Frühkurier.",
                 "fragen": [{"frage": "…?", "antworten": ["…", "…", "…"], "richtig": 1, "erklaerung": "optional"}], "breite": 1},
  "sudoku": {"stufe": "mittel"},
  "zitat": {"text": "…", "autor": "…"},
  "comic": {"titel": "…",
            "panels": [{"bild": "Two tardigrades in a petri dish inside a lab freezer, one looking at a wall clock, …",
                        "text": "…"}]},
  "notiz": "optional: ein Satz der Redaktion, z. B. Korrektur"
}
```
Felder ohne Inhalt weglassen. `ausgabe_nr` = Anzahl `*.json` in `ausgabe/` + 1.
In `text_html` nur `<p>`, `<b>`, `<i>`.
