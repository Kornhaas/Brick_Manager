# Fotoinventur vom 10. Dezember 2026

## Ergänzung: Positionszählung von unten

Nach erneuter Bestätigung **„server ist gestoppt“** wurden am selben Tag die
319 gespeicherten Fotopositionen auf die gewünschte Zählung von unten umgestellt.
Position 1 ist jetzt die unterste physische Box. Die ursprünglichen Fotoangaben
und die weiter unten stehenden Tabellen bleiben als historische Ablesung **von
oben** erhalten; sie sind nicht die aktuelle Anzeige der Anwendung.

Die Vorwärtsmigration nutzt die vollständigen Höhen aller 28 Türme, einschließlich
physischer Plätze ohne bestätigte Datenbankzuordnung. Beispielsweise wird Box 483
von Turm 28/10 oben zu Turm 28/01 unten; Box 388 in Turm 22 von 01 oben zu 04 unten.
Die zwei Sammlungseinträge am gemeinsamen Platz Turm 28/07 oben teilen sich auch
weiterhin denselben Platz, jetzt 04 unten. Die offene Zuordnung von Box 84 bleibt
unverändert. Sammlung: **478 Einträge, 319 mit Lagerplatz**.

Die Umrechnung wurde auf einer konsistenten Kopie zweimal geprüft, einschließlich
SQLAlchemy-Lesen, Schreiben mit Rollback und lesbarer Ausgangssicherung. Vor der
atomaren Installation wurde die unveränderte Ausgangsdatei per SHA-256 geprüft.
Anschließend wurde die installierte Datei frisch und ausschließlich lesend
geöffnet: `integrity_check=ok`, alle 31 übrigen Tabellen und sämtliche anderen
Setfelder unverändert, dieselben 48 bestehenden Fremdschlüsselverletzungen,
keine Journal-/WAL-/SHM-Nebendateien.

Sicherungen und Nachweise:

- `data/instance/backups/before-bottom-positions-20261210-193149.db`
- `data/instance/backups/after-bottom-positions-20261210-193149.db`
- `data/output/set-location-bottom-20261210-193149/installed.json`
- `data/output/fotoinventur-20261210/boxen_von_unten.csv`: alle 333 physischen
  Beobachtungen mit ursprünglicher Position von oben, voller Turmhöhe und neuer
  Position von unten; das ursprüngliche `boxen.csv` bleibt unverändert.

Die [Bedienung](../guides/user-guide.md#turm-oder-lagerplatz-der-setbox) verwendet
nun getrennte Dropdowns. Ein produktiver App-Start, Serverneustart oder Fortsetzen
des Syncs wurde dabei nicht durchgeführt. Der Nachweis betrifft die installierte
Datenbankdatei; der entfernte Container wurde nicht bedient.

## Stand nach bestätigter Offline-Einspielung vor der Umnummerierung

Nach ausdrücklicher Bestätigung **„Server gestoppt, Sync pausiert“** wurde die
vollständige 435er-Sicherung erneut als Basis verwendet. Die geprüfte und
installierte Sammlungsdatei enthält nun **478 Sets bis Box 483**, davon
**319 mit Lagerplatz**. Boxen 431–440 sind wieder enthalten; die 43 neuen
Fotoeinträge 441–483 stehen auf `unknown`. Die Zuordnung von Box 84 bleibt offen.

Die Ersatzteil-Bereinigung wurde auf der vorbereiteten Kopie ausgeführt und mit
dieser eingespielt: **20 gezählte Teile in 14 Sets**, entsprechend 40 geänderten
Mengenzeilen. Die Gesamtmenge je Setkopie/Teilenummer/Farbe bleibt erhalten.
Wiederholte Foto- und Bereinigungsläufe auf der Kopie verändern nichts mehr.
Die neuere 435er-Basis bewahrt auch die gegenüber dem alten 425er-Stand neueren
Zählstände. Zwei nach dem ersten Abgleich eingetroffene Etikettmarkierungen für
Box 184 und 189 wurden separat erkannt und zusätzlich erhalten.

Die geprüfte Kandidatendatei wurde als SQLite-Sicherung im Zielverzeichnis
bereitgestellt und nach Prüfung des unveränderten Ausgangsbestands atomar
eingesetzt. Die anschließend frisch und ausschließlich lesend geöffnete
Sammlungsdatei besteht `PRAGMA integrity_check`; sämtliche Tabelleninhalte stimmen
mit der vorbereiteten Datei überein. Die problematische Dreamzzz-Listenabfrage
liest 38 Zeilen. Nach Abschluss existieren keine Journal-/WAL-/SHM-Nebendateien.
Die 48 bereits bestehenden Fremdschlüsselverletzungen wurden nicht vermehrt.

Zusätzliche Sicherungen vor und nach dieser Operation:

- `data/instance/backups/before-offline-update-20261210-172138.db`: der zuletzt
  sichtbare 425er-Stand einschließlich der beiden neuen Etikettmarkierungen.
- `data/instance/backups/after-offline-update-20261210-172138.db`: der geprüfte
  478er-Stand einschließlich Lagerplätzen und Mengenbereinigung.

Vergleiche, Zwischenstände, Mengenänderungen und Installationsquittung liegen
unter `data/output/fotoinventur-20261210/offline-20261210-172138/`;
`aktueller_status.json` enthält den aktuellen Abschlussstatus. Die früheren
Quittungen und Sicherungen bleiben als Historie erhalten. Kein App-Start,
Scheduler, Serverneustart oder Deployment wurde durch den Agenten ausgeführt.
Die neue Bedienoberfläche ist weiterhin nur lokal vorbereitet. Die Prüfung
belegt die installierte Datei, keinen bereits gestarteten entfernten Container.

## Zwischenstand nach der älteren Benutzer-Wiederherstellung

Der Benutzer hat anschließend eine Datenbank wiederhergestellt und bestätigt,
dass das System wieder läuft und **425 Einträge** anzeigt. Der hier sichtbare
Bestand bestätigt lesend 425 Einträge bis Box 430, ohne `storage_location` und
ohne Transaktionsjournal. Die Fotoänderungen waren in diesem Zwischenstand
zurückgenommen; die Zuordnungen und Boxnummern 441–483 waren damals noch nicht
erneut eingespielt. Vor der anschließenden Offline-Einspielung wurden sie erneut
gegen die vollständige Sicherung geprüft.

Die hier erhaltene Sicherung
`data/instance/backups/before-photo-locations-20261210.db` enthält dagegen
**435 Einträge bis Box 440**. Der derzeit aktive Stand ist somit älter als diese
geprüfte Sicherung. Zusätzlich darin enthaltene Boxen:

| Box | Setnummer |
| --- | --- |
| 431 | 40918-1 |
| 432 | 40914-1 |
| 433 | 6671142-1 |
| 434 | 10343-1 |
| 435 | 42145-1 |
| 436 | 21325-1 |
| 437 | 60454-1 |
| 438 | 77256-1 |
| 439 | 77240-1 |
| 440 | 77253-1 |

Der abweichende Inhalt der tatsächlich eingespielten Datei ist nicht geklärt.
Bis zu diesem Zwischenstand hatte der Agent keine erneute produktive
Wiederherstellung oder Fotoeinspielung vorgenommen. Die Fotoartefakte sowie
Sicherungen vor und nach dem Import blieben erhalten. Die Mengenbereinigung
wurde vor der späteren Offline-Einspielung anhand der gewählten Basis neu geprüft.

## Ergebnis des historischen Imports und Grenzen

333 sichtbare Boxpositionen in 28 nummerierten Türmen wurden erfasst. Überlappungen der Fotos 3/6, 4/9, 7/8/10/11 und der nachgereichten Übersichten sind zusammengeführt. Die zwei Seiten des Eckturms sind dieselben Boxen.

276 bestehende Kopien erhielten `storage_location`; 43 neue Kopien für 41 zuvor nicht in der Sammlung vorhandene Setnummern wurden mit Status `unknown` angelegt (Boxen **441–483**). Die Sammlung enthält danach **478 Einträge**, davon **319 mit Lagerplatz**. Vorhandene Mengen, Status und Etikettflags blieben unverändert. Neue Kopien besitzen noch keine erfassten Teilebestände; aus dem Foto wurde keine Vollständigkeit abgeleitet.

Das neue Feld wurde mit genau `20261210_set_storage_location.py` ergänzt und mit Prüfsumme journalisiert. Kein Anwendungsstart, Scheduler, Gesamtlauf alter Migrationen oder Serverneustart. Die Anzeige des Felds benötigt den lokal vorbereiteten Anwendungscode; ein Deployment ist nicht erfolgt.

Die Fotos erlauben keinen Schluss, dass nicht erkannte Boxen physisch fehlen. 159 der vorherigen Sammlungseinträge haben keine eindeutige Foto-Zuordnung (darunter Box 84).

## Nummerierung

Turm 1 und 2 übernehmen die handschriftlichen Nummern. Auf der Front läuft die Zählung nach links bis Turm 16. Andere Tischseiten und Einzelstapel bekommen eigene Nummern. **Position 01 ist jeweils ganz oben.** Außer 1/2 sind dies vergebene Systemnummern; die Möbel wurden nicht physisch beschriftet.

| Turm | Orientierung | Oberstes Set | Fotos |
| --- | --- | --- | --- |
| 01 | Front rechts, vorhandene 1; Ecke, zwei Ansichten derselben Boxen | 71779-1 | 11 + neue Nahaufnahme |
| 02 | Front, direkt links von Turm 1; vorhandene 2 | 60218-1 | 11 + neue Nahaufnahme |
| 03 | Front, links von Turm 2 | 70755-1 | 11 + neue Nahaufnahme |
| 04 | Front, links von Turm 3 | 76124-1 | 10 + neue Nahaufnahme |
| 05 | Front, links von Turm 4 | 6401-1 | 10 |
| 06 | Front, links von Turm 5 | 6683-1 | 10 / 7 rechts |
| 07 | Front, links von Turm 6 | 6809-1 | 7 rechts |
| 08 | Front, links von Turm 7 | 31146-1 | 7 Mitte |
| 09 | Front, links von Turm 8 | 6480-1 | 7 links |
| 10 | Front, links von Turm 9 | 75871-1 | 8 rechts / 7 linker Rand |
| 11 | Front, links von Turm 10 | 70666-1 | 8 Mitte |
| 12 | Front, links von Turm 11, rechts vom Holzpfosten | 6646-1 | 8 links |
| 13 | Front, links vom Holzpfosten, rechter weisser Stapel | 41391-1 | 9 rechts / neue Uebersicht 2 |
| 14 | Front, mittlerer weisser Stapel links vom Pfosten | 71778-1 | 9 Mitte / 4 rechts |
| 15 | Front, linker hoher weisser Stapel | 60466-1 | 9 links / 4 Mitte |
| 16 | Front, niedriger Viererstapel links neben Turm 15 | 40918-1 | 4 unten links / 9 linker Rand |
| 17 | Andere Tischseite, Foto 5 linker Stapel, oben 40819 | 40819-1 | 5 links |
| 18 | Andere Tischseite, Foto 5 rechter Stapel, oben 10355 | 10355-1 | 5 rechts |
| 19 | Andere Tischseite, Foto 6 linker Hauptstapel, oben 31163 | 31163-1 | 6 links |
| 20 | Grosse Boxen, Foto 3 links; auch Foto 6 rechts | 31389-1 | 3 links / 6 rechts |
| 21 | Grosse Boxen, Foto 3 rechts, oben 71756 | 71756-1 | 3 rechts |
| 22 | Separater Viererstapel zwischen Holzpfosten | 60501-1 | 1 |
| 23 | Foto 2 ganz links, niedriger brauner Stapel | 31124-1 | 2 links |
| 24 | Foto 2 zweiter Stapel von links | 6655-1 | 2 |
| 25 | Foto 2 dritter Stapel von links | 4005-1 | 2 |
| 26 | Foto 2 vierter Stapel von links | 8838-1 | 2 |
| 27 | Foto 2 fuenfter Stapel von links | 6628-1 | 2 |
| 28 | Foto 2 rechts, grosser weisser Eckturm, zwei sichtbare Seiten | 31119-1 | 2 rechts |

## Doppelte und unklare Beschriftungen

- **84 / 6989-1 steht auf zwei getrennten Boxen**, Turm 17, Position 10 und 12 (Foto 5). Die Datenbank enthält nur Box 84; sie wurde nicht auf eine der beiden Positionen festgelegt und keine Kopie automatisch gelöscht oder umnummeriert.
- **6356-1** ist zweimal ohne Boxnummer sichtbar: Turm 24/02 und 27/03. Beide physischen Kopien wurden neu angelegt.
- **6357-1** ist zweimal im selben Stapel sichtbar: Turm 26/02 und 26/03. Beide physischen Kopien wurden neu angelegt.
- Weitere wiederholte Setnummern mit verschiedenen bestätigten Boxnummern sind mehrere Kopien, kein Nummernfehler: etwa 60181-1 (216/242/303), 6697-1 (83/173/174), 6368-1 (52/53/54) und 30688-1 (229/267/268).
- Turm 27/06: gelesene Nummer `195-1`, Bild zeigt einen Tankwagen, Katalogeintrag jedoch ein Flugzeug. Turm 27/07: Nummer als `197-2` gelesen, kein passender Katalogeintrag. Beide bleiben offen; es wurden keine erfundenen Katalognummern angelegt.
- Turm 28/07 trägt zwei Setnummern **60360-1 + 60333-1**. Zwei Sammlungseinträge teilen sich diesen physischen Lagerplatz; beide neuen Boxnummern gehören auf diese Box. Ablesung im vergrößerten Original kontrolliert; [Katalogzuordnung der beiden Stunt-Sets](https://www.bricklink.com/catalogList.asp?catID=1160).

## Vorschläge für bereits vorhandene Setnummern ohne sichtbare Boxnummer

Die Tabelle nennt Kandidaten, keine bestätigte Identität. Ein bereits anderweitig belegter Kandidat kann bedeuten, dass eine weitere physische Kopie noch nicht separat erfasst ist.

| Turm / Position | Setnummer | Vorschlag Boxnummer | Bereits zugeordnet |
| --- | --- | --- | --- |
| 22 / 03 | 31116-1 | 79 | 79: offen |
| 22 / 04 | 6073-1 | 108 | 108: Turm 19 / Position 11 von oben |
| 23 / 01 | 31124-1 | 65 | 65: Turm 08 / Position 14 von oben |
| 23 / 02 | 31123-1 | 97, 253 | 97: Turm 12 / Position 08 von oben; 253: Turm 13 / Position 09 von oben |
| 24 / 03 | 6652-1 | 50 | 50: Turm 10 / Position 06 von oben |
| 25 / 01 | 4005-1 | 4 | 4: Turm 05 / Position 02 von oben |
| 25 / 04 | 31088-1 | 113, 234 | 113: Turm 10 / Position 03 von oben; 234: Turm 02 / Position 11 von oben |
| 25 / 06 | 6621-1 | 9 | 9: Turm 07 / Position 08 von oben |
| 26 / 05 | 6694-1 | 17 | 17: Turm 07 / Position 07 von oben |
| 27 / 02 | 6480-1 | 67 | 67: Turm 09 / Position 01 von oben |
| 27 / 09 | 6523-1 | 28 | 28: Turm 06 / Position 11 von oben |

## Neue Boxnummern

Die neuen Einträge stehen auf `unknown`; Etiketten gelten weiterhin als nicht gedruckt.

| Box | Setnummer | Turm / Position |
| --- | --- | --- |
| 441 | 31079-1 | 22 / 02 |
| 442 | 31113-1 | 23 / 03 |
| 443 | 30644-1 | 23 / 04 |
| 444 | 31127-1 | 23 / 05 |
| 445 | 76914-1 | 23 / 06 |
| 446 | 6655-1 | 24 / 01 |
| 447 | 6356-1 | 24 / 02 |
| 448 | 6630-1 | 24 / 04 |
| 449 | 6642-1 | 24 / 05 |
| 450 | 6896-1 | 24 / 06 |
| 451 | 6830-1 | 24 / 07 |
| 452 | 1972-1 | 24 / 08 |
| 453 | 6686-1 | 24 / 09 |
| 454 | 6885-1 | 25 / 02 |
| 455 | 1572-1 | 25 / 03 |
| 456 | 60312-1 | 25 / 05 |
| 457 | 6832-1 | 25 / 07 |
| 458 | 6750-1 | 25 / 08 |
| 459 | 6688-1 | 25 / 09 |
| 460 | 8838-1 | 26 / 01 |
| 461 | 6357-1 | 26 / 02 |
| 462 | 6357-1 | 26 / 03 |
| 463 | 1528-1 | 26 / 04 |
| 464 | 6501-1 | 26 / 06 |
| 465 | 6893-1 | 26 / 07 |
| 466 | 3626-1 | 26 / 08 |
| 467 | 310-1 | 26 / 09 |
| 468 | 6628-1 | 27 / 01 |
| 469 | 6356-1 | 27 / 03 |
| 470 | 6504-1 | 27 / 04 |
| 471 | 6521-1 | 27 / 05 |
| 472 | 6805-1 | 27 / 08 |
| 473 | 31119-1 | 28 / 01 |
| 474 | 8855-1 | 28 / 02 |
| 475 | 31084-1 | 28 / 03 |
| 476 | 31137-1 | 28 / 04 |
| 477 | 31131-1 | 28 / 05 |
| 478 | 7824-1 | 28 / 06 |
| 479 | 60360-1 | 28 / 07 |
| 480 | 60333-1 | 28 / 07 |
| 481 | 31107-1 | 28 / 08 |
| 482 | 31093-1 | 28 / 09 |
| 483 | 6981-1 | 28 / 10 |

## Dateien und Verifikation

Die lokalen Auftragsdateien liegen unter `data/output/fotoinventur-20261210/` (von Git ausgeschlossen): `manifest.json`, `applied.json`, `boxen.csv`, `neue_boxnummern.csv`, `vorschlaege_ohne_boxnummer.csv`, `mehrfach_sichtbare_sets.csv`, `nicht_eindeutig_zugeordnet.csv`, `collection_before.json` sowie die nachvollziehbaren Operationsskripte. Die CSV-Dateien verwenden Semikolon und UTF-8 mit BOM.

Wiederherstellungspunkt: `data/instance/backups/before-photo-locations-20261210.db` über die SQLite-Backup-API. An einer entbehrlichen Kopie wurden ein absichtlich ausgelöster Fehler mit vollständigem Rollback einschließlich Schema, erfolgreicher Lauf, erneuter Lauf ohne Änderungen und Lesbarkeit der ursprünglichen Sicherung geprüft. Beim Produktivlauf blieben die Prüfsummen aller 31 anderen Tabellen und die vier bisherigen Felder aller 435 vorhandenen Kopien gleich. 48 bereits bestehende Fremdschlüsselverletzungen wurden nicht vermehrt. Die spätere unabhängige Nur-Lese-Kontrolle bestätigte 478 Einträge, 319 Lagerplätze und höchste Boxnummer 483.

Beim ersten Import wurde die Ersatzteil-Bereinigung aus Thema 4 nur lesend vorausberechnet: 20 Teile in 14 Sets waren umtragbar (40 Mengenzeilen). Erst die oben beschriebene spätere Offline-Einspielung hat diese Mengenänderung übernommen.

## Später aufgetretenes Transaktionsjournal

Nach dem erfolgreichen Commit und dem ersten unabhängigen Leseabgleich erschien
ein neues `brick_manager.db-journal` (Dateizeit 17:02:03). Ein späterer normaler
Nur-Lese-Zugriff verlangt Recovery und scheitert mit `attempt to write a readonly
database`. Ein ausschließlich auf einer entbehrlichen Kopie ausgeführter
Recovery-Versuch mit diesem Journal scheitert mit `database disk image is
malformed`. Das ist kein Nachweis einer Beschädigung der Hauptdatei allein.

Eine stabile Kopie ausschließlich der Hauptdatei wurde ohne Journal lesend
geprüft: `PRAGMA quick_check` ergibt `ok`, alle 319 Lagerplätze und 478 Einträge
sind vorhanden. Alle Setzeilen sowie die Prüfsummen der 31 anderen Tabellen
stimmen mit dem erfolgreichen Probelauf überein. Daraus wurde zusätzlich
`data/instance/backups/after-photo-locations-20261210-verified.db` über die
SQLite-Backup-API erzeugt. Befunde stehen in `final_inspection.json`.

Die Herkunft des späteren Journals ist ungeklärt; ein anderer Rechner oder
Dateisynchronisierung ist bislang nur eine Möglichkeit. Produktive Hauptdatei
und Journal wurden bei dieser Untersuchung nicht wiederhergestellt, gelöscht
oder verändert. Weitere produktive Schreibzugriffe wurden damals bis zu einer
geklärten Offline-Situation ausgesetzt; während dieser Untersuchung wurde keine
Reparatur oder Wiederherstellung ausgeführt.

Die anschließend vom Benutzer gemeldeten Serverlogs zeigen `disk I/O error`
beim Setlisten-Lesen ab 16:03 UTC (17:03 Ortszeit), während `/health` HTTP 200
liefert. Der bisherige Healthcheck liest mit `SELECT 1` keine Sammlungstabelle;
der lokale Code prüft jetzt `user_sets`. Der gemeldete Container
`3fb82d5a6676` existiert nicht im hier erreichbaren Docker-Kontext
`desktop-linux`. Auf diesem Kontext laufen keine Container; damit ist der
Mount-Pfad der betroffenen Serverumgebung noch nicht verifiziert.
