# Tests

Die Suite nutzt pytest, eine temporäre SQLite-Datenbank, Flask-Testclients und gemockte externe HTTP-Grenzen. Die Konfiguration steht in `pytest.ini`, gemeinsame Fixtures in `brick_manager/tests/conftest.py`.

Der Backup-Symlinktest wird unter Windows ausschließlich bei fehlendem
Symlink-Recht (WinError 1314) als übersprungen ausgewiesen. Unter Linux läuft
dieser Schutztest vollständig; andere Symlinkfehler werden nicht unterdrückt.

## Fachwechsel und Etiketten

`poetry run python -m pytest brick_manager/tests/test_shelf_reorganization.py brick_manager/tests/test_label_reprint_queue.py mcp_server/tests/test_transport.py`
prüft Fachwechsel, Druckvormerkung und die lokale MCP-Verbindung mit Testdaten.

## Fotoabgleich und gemischte Druckliste

`node --test tests/js/label_marks.cjs` prüft die Auswahl und Bestätigung einzelner voller Bögen je Format, die Priorität fester Größen und den Abbruch.
Die Python-Tests für Etiketten prüfen zusätzlich Mehrfachbelegung, Fach/Box, Bildgröße, Abstände und die PDF-Seitenzahl.
`brick_manager/tests/test_shelf_reorganization.py` prüft zusätzlich Teilfotos,
falsche Beschriftungen, Auslagerung, Neunummerierung und beide PDF-Formate.

## Gemeinsames SQLite-Volume und schreibgeschützte Entwicklung

Für Set-Lagerplätze prüfen `test_set_location_api.py` und
`test_set_location_plan_migration.py` Authentifizierung, Vorschau, Konflikte,
Bestätigung, Wiederholung und SQLite-Transaktionen auf Testbeständen.
`test_tower_reconciliation.py` prüft auch den geteilten Platz 4 in Turm 28.
`test_set_box_info_api.py` und `test_part_box_info_api.py` prüfen getrennte
Fehlteile, physische Boxadressen und den Umgang mit offenen Mengen.
Mit installiertem `uv` startet `python -m unittest discover -s mcp_server/tests`
den echten MCP-Prozess über stdio gegen einen lokalen HTTP-Testserver.
Die [Betriebsanleitung](set-location-api.md) beschreibt den Zugang für Codex.

Die Startverträge werden mit echten temporären SQLite-Dateien geprüft:
`test_readonly_development.py` startet auch den tatsächlichen App-Loader in
einem Kindprozess. Migrationen, `create_all()` und Scheduler dürfen nicht
aufgerufen werden; direkte SQL-/ORM-Schreibversuche und POST müssen scheitern,
die Quelldatei bleibt bytegleich. Ein fehlender Bestand wird nicht neu erzeugt.

`test_collection_volume.py` prüft explizite Initialisierung, Vergleich sämtlicher
Tabellen, zusätzliche Sicherung, unveränderte Quelle, Ablehnung vorhandener Ziele
und ungültiger Dateien. Ein absichtlich abgebrochener SQLite-Schreiber erzeugt
ein echtes Hot Journal; die Initialisierung muss es ausschließlich auf der Kopie
zurückrollen. `test_backup_service.py` ergänzt die Veröffentlichung eines fertigen
Snapshots in einen anderen Ordner und den Prüfsummenfehler ohne sichtbaren
fertigen Backup-Namen.

`test_catalog_staging.py` prüft atomare Katalogübernahme, erhaltene Nutzerzeilen
und alte referenzierte Katalogeltern, Rollback nach teilweiser Übernahme, leere
Vorbereitung, Downloadabbruch und einen echten Fehler erst im zweiten CSV-Block.
Weitere Fälle erhalten führende Nullen und wörtliche `NA`-Kennungen/-Namen und
weisen nicht numerische Zahlenfelder ohne Verlust der alten Tabelle ab.
Separate Verbindungen/Threads prüfen parallele WAL-Leser während der Übernahme;
eine zweite schreibende Verbindung muss während der Abschlussvalidierung frei
bleiben. Die Importsperre wird zusätzlich zwischen zwei echten Prozessen geprüft.

`test_server_scripts.py` führt die tatsächlichen PowerShell-Einstiege mit
ersetzten Docker-/HTTP-Grenzen aus: Prüfung vor `up`, Abbruch bei Dockerfehler,
laufender Writer, schreibgeschützte Quelle und getrenntes Entwicklungsziel.
Die Laufzeit PowerShell (`pwsh`) ist dafür erforderlich; ohne sie wird diese
Werkzeuggrenze ausdrücklich als übersprungen gemeldet.

Zusätzlich mit einer lokalen Docker-Engine und einem vorhandenen Laufzeitimage:

```powershell
$env:BRICK_VOLUME_TEST_IMAGE = "docker.io/kornhaas/bricks_manager:main"
python tests/integration/sqlite_volume_smoke.py
```

Der Ablauf benötigt nur Python-Standardbibliothek und Docker. Er verwendet
ausschließlich synthetische Dateien und eindeutig benannte Test-Volumes/-Container,
prüft leeres Volume, Initialisierung/Sicherung, Überschreibschutz, Produktion mit
WAL sowie gleichzeitig gestartete Entwicklung mit physisch schreibgeschütztem
Mount, Dashboard und Setdetail, 423 auf Änderung und unveränderte Snapshot-Tabelle.
Er bindet keinen produktiven Datenordner ein und entfernt nur seine eigenen
Testressourcen. Der veröffentlichende Docker-Workflow führt denselben Ablauf am
gebauten Image nach dessen Startprüfung aus.

Unter Linux kann der Container den Besitzer des temporären Backup-Bind-Mounts
auf seinen Anwendungsnutzer ändern. Vor dem Entfernen der Testdateien wird nur
dieser private `brick-volume-smoke-*/backups`-Ordner auf UID/GID des Runners
zurückgesetzt. `test_docker_smoke_cleanup.py` prüft den tatsächlichen Helper mit
ersetzter Docker-Grenze und die Ablehnung fremder Pfade. Auf Windows ohne
POSIX-UID/GID ist dieser Besitzwechsel nicht nötig. Fehler werden weiterhin
gemeldet; die Bereinigung ignoriert keine Rechtefehler und fasst keine
produktiven Datenordner an.

## CI-Umgebungsisolation

`test_ci_poetry_isolation.py` führt die tatsächlichen Konfigurationsbefehle der
drei Test-/Pylint-Workflows in temporären Projekten aus. Ein gestarteter Python-
Prozess muss innerhalb der jeweiligen `.venv` und ohne globale Site-Packages
laufen. Globale Poetry-Konfiguration und aktive Entwicklungsumgebungen werden
dabei nicht verändert. Damit wird die Voraussetzung geprüft, dass die
Projektinstallation Poetries eigene Abhängigkeiten nicht austauscht.

## Datenbankzugriff im Healthcheck

`test_health_database_read.py` reproduziert den irreführend gesunden Zustand,
bei dem `SELECT 1` gelingt, aber ein echter Sammlungszugriff mit I/O-Fehler
scheitert. `/health` muss dann HTTP 500 liefern; eine lesbare leere Sammlung
bleibt gesund. Die Prüfung simuliert den Datenbankfehler an der SQL-Grenze und
führt keine Recovery an Produktivdaten aus.

## Bereinigung gezählter Ersatzteile

`test_spare_reconciliation.py` umfasst 19 Fälle: Beispiel 3+1 → 4+0,
Bedarfs-/Quellenbegrenzung, Nullzählung, Teile-/Farb-/Kopiengrenzen,
modellübergreifende Minifigurenteile, doppelte Bedarfszeilen, Originalverpackt,
Metadaten, Wiederholung, Filtererhalt, mehr als eine Ergebnisseite, ungültige
und doppelte Filter, CSRF sowie vollständiges Rollback nach einem veralteten
Quellwert oder fehlgeschlagenem Commit.

`tests/browser/spare_reconciliation_smoke.py` bedient den Formularablauf mit
Tastatur, echtem CSRF-Token, gefilterter Auswahl und Wiederholung bei 1440 Pixeln
sowie bei 390 Pixeln ohne JavaScript. Er prüft die gespeicherten Mengen, die
unveränderte andere Kopie und fehlenden horizontalen Überlauf. Alle diese
Schreibprüfungen verwenden synthetische, isolierte Datenbanken. Eine separat
autorisierte produktive Offline-Einspielung und deren tatsächliche Dateiprüfungen
sind im [Fotoinventurbericht](../history/2026-12-10-fotoinventur.md) dokumentiert;
sie gehören nicht zum automatischen Testlauf.

## Fehlteilfilter nach Boxnummern

### Turm-/Positionsauswahl und Zählung von unten

`test_set_storage_dropdowns.py` prüft in 14 Fällen die getrennten Auswahlfelder,
bestätigte Stringwerte, Löschen, gemeinsame Plätze, wachsende Optionen und den
Erhalt freier Bestandsangaben. Unvollständige, gemischte, übergroße oder ungültige
Paare müssen die gesamte Bearbeitung einschließlich Mengenänderungen ablehnen.
`test_set_positions_bottom_migration.py` prüft die Umrechnung mit Lücken in der
Zuordnung, geteilte Plätze, unbekannte/ungültige Türme, unveränderte Metadaten,
Wiederholung und Wiederherstellung aus dem Backup (zwei Tests).

`tests/browser/set_storage_dropdown_smoke.py` prüft bei 1440/390 Pixeln
Positionsänderung mit gemeinsamem Payload, Löschen, unvollständige Auswahl,
Netzwerkfehler mit Wiederholung und Neuladen. Ein dritter Ablauf bei 390 Pixeln
ohne JavaScript erhält einen freien Lagerplatz und ersetzt ihn anschließend
durch eine Turm-/Positionsauswahl. Alle drei Abläufe verwenden isolierte Daten
und prüfen auch den gespeicherten Zustand sowie fehlenden horizontalen Überlauf.
Am 10. Dezember 2026 bestanden diese drei Abläufe und beide aktualisierten
Build-Readiness-Abläufe. Der vollständige lokale pytest-Lauf bestand mit
931 Tests, einem Windows-Symlink-Skip und 79,30 % Coverage; Node: 30 Tests.
BasedPyright und Ruff/Format bestanden für den geänderten Code.

Die separat autorisierte Offline-Umrechnung der Sammlung ist im
[Fotoinventurbericht](../history/2026-12-10-fotoinventur.md) dokumentiert. Sie ist
kein Bestandteil der automatischen Tests und startet die Anwendung nicht.

### Bestehende Filter- und Fortschrittsprüfungen

`test_model_completion.py` prüft die Trennung von Modell-/Ersatzteilmengen
einschließlich Minifigurenteilen, gemeinsamen Bestandsfiltern, bestätigten
Speicherantworten, Dashboard, Originalverpackt, fehlendem Inventar und
ausgeblendeten Ersatzteilen. `test_set_storage_location.py` prüft Erfassung,
Suche, Löschen, Escape-Ausgabe und atomare Ablehnung ungültiger Lagerplätze.
`test_set_storage_migration.py` migriert ein altes Set-Schema, wiederholt den
Lauf, erhält Status/Etikettenstatus, schreibt über SQLAlchemy und prüft die
Wiederherstellung des alten Schemas aus einem SQLite-Backup. Die produktive
Sammlung ist an keiner dieser Prüfungen beteiligt.

`tests/browser/set_build_readiness_smoke.py` prüft bei 1440/390 Pixeln das
getrennte Fortschrittsfeedback nach Ersatzteil-/Modellteiländerungen sowie
Speichern, Neuladen, Suchen und Entfernen eines Setbox-Lagerplatzes. Die
temporäre Test-App verwendet synthetische Daten und blockiert externe Requests.
Die bisherigen Detail-, Originalverpackt- und Fehlteilfilter-Läufe bleiben
zusätzliche Prüfungen für Navigation, Schutz offener Mengen und Tastaturbedienung.

`test_sealed_status.py` umfasst 25 Tests einschließlich 20 neuer Regressionen
für originalverpackte Kopien mit alten Null-/Teilzählmengen: HTML und alle
Fehlteil-JSON-Lesewege, reguläre/Ersatz-/Minifigurenteile, gemischte Boxauswahl,
Bestandsfilter, Setfortschritt, Dashboard, lokale Sync-Lesewege sowie Statuswechsel
ohne Überschreiben der Einzelzählungen. Elf der ersten zwölf neuen Fälle
scheiterten am alten Code; der bereits korrekte Rückwechsel blieb grün.

`tests/browser/sealed_inventory_smoke.py` prüft Box 389 in einer synthetischen
Sammlung bei 1440/390 Pixeln: keine Fehlpositionen, volle Summen, erklärter
Einzelzählstand, Abweichungsfilter und Speichern beider Statuswechsel ohne
Neuladen der Detailseite. Externe Requests sind blockiert. Die Prüfung verwendet
die Test-App und keine Produktivdaten; sie führt keinen Rebrickable-Abgleich aus.

```powershell
poetry run pytest --no-cov -q brick_manager/tests/test_sealed_status.py
poetry run python tests/browser/sealed_inventory_smoke.py
```

`test_missing_parts_filter.py` prüft 38 Fälle mit synthetischen Boxen innerhalb
und außerhalb von `390-401`: beide Grenzen, Einzelnummern, führende Nullen,
Listen, kopierte Bereichsstriche, Minifigurenteile, Ersatzteile sowie leere und
ungültige Auswahlen. Menü, Seitentitel und Hauptüberschrift müssen übereinstimmen.
`tests/browser/missing_parts_filter_smoke.py` übermittelt das echte GET-Formular
per Knopf und Enter, prüft Mehrbox-Rückkehr aus der Setdetailseite, Gruppen,
Ersatzteilauswahl, typisierte Mengenspeicherung mit Fehler/Wiederholung,
Korrektur leerer/ungültiger Treffer und Zurücksetzen bei 1440/390 Pixeln. Externe
Ressourcen sind dabei blockiert; dies ist ein Funktionstest, kein visueller Audit.

```powershell
poetry run pytest --no-cov -q brick_manager/tests/test_missing_parts_filter.py
poetry run python tests/browser/missing_parts_filter_smoke.py
```

`test_collection_filters.py` umfasst 26 Regressionen für beide gemeinsamen
Filterleisten, kombinierte Boxbereiche/Listen, Rückkehrkontext, ungültige
Eingaben, Gruppen, zusammengesetzte Filter und begrenzte Ergebnisseiten.
Vier Fälle prüfen den direkten Kategorie-/Farbe-Wechsel mit Filtererhalt,
Seitensprung und identischen Positionen bei unterschiedlichen Gruppen.
Der Fehlteil-Browserlauf prüft außerdem Tastaturbedienung, Neuladen und Zurück,
Filterentwürfe sowie die Sperre während einer laufenden, fehlgeschlagenen oder
ungültigen Mengenspeicherung bei 1440/390 Pixeln. Ein zusätzlicher Durchlauf
ohne JavaScript prüft die nativen Gruppierungslinks. Die Wiederfreigabe nach
Korrektur auf eine bestätigte Menge wird auch im JavaScript-Controller-Test
`tests/js/dashboard_quantities.cjs` abgesichert.

## Gemeinsamer Seitenrahmen

`test_app_shell.py` prüft 24 reale HTML-Wege sowie Ergebnis-/Fehleransichten:
genau einen Hauptbereich, eine Hauptüberschrift, einen gemeinsamen Seitenkopf,
Sprunglink, eindeutige IDs und jeweils eine Einbindung der gemeinsamen
Styles/Bootstrap-Ressourcen. Die anfänglichen 26 Fälle wurden am alten Stand
rot nachgewiesen. Ein weiterer Fall sichert unabhängige Lagereditoren und
Tabellen für mehrere Scanergebnisse ab.

`tests/browser/app_shell_smoke.py` prüft 58 Seiten-/Viewport-Kombinationen
(1440/390 Pixel), darunter gefüllte Such-, Scan- und Lagerorttabellen, Fehler-
und Leeransichten. Es prüft die echte HTML-/CSS-/Bootstrap-Ausgabe, mobile
Navigation, sichtbare Knopftexte, DOM-IDs, Formularübermittlung mit gültiger
und unbekannter Teilenummer, Sprunglink/Fokus und Druckansicht. Die Datenbank
ist temporär im Speicher; Anleitungen und Bilder sind synthetisch/lokal.
Externe Integrationsrequests werden blockiert. Optional kann
`BRICK_VISUAL_CDN_CACHE` unveränderte Vendor-Dateien bereitstellen (Dateiname:
SHA-256 der vollständigen URL); sonst lädt Playwright die vorhandenen CDN-Dateien.
`BRICK_VISUAL_ARTIFACTS` bewahrt die Screenshots im gewünschten Ordner auf.

```powershell
poetry run pytest brick_manager/tests/test_app_shell.py -q
poetry run python tests/browser/app_shell_smoke.py
node --test tests/js/*.cjs
```

Playwright und ein Chromium-/Edge-Browser werden wie für die bestehenden
Browserläufe benötigt. Die Setdetail-, Set-PDF-, Lagerseiten- und
Lageretikettenläufe bleiben eigenständige Funktionsnachweise. Die Prüfung ist
kein vollständiger WCAG-Audit, keine Nutzungsstudie und kein physischer Drucktest.

## Deutsche Oberfläche

`test_german_ui.py` sichert Sprache und Navigation für alle 24 realen Seitenwege,
einheitliche Setstatus bei unveränderten Filterwerten und originale Katalognamen.
Weitere Fälle prüfen dynamische Meldungen, unangetastete Adresswerte sowie die
gemeinsame Übersetzung einer weiterhin englischen API-Antwort. Die anfänglichen
25 Sprachfälle scheiterten am gemischten Stand und wurden anschließend grün.

`tests/js/ui_text.cjs` prüft bekannte/unbekannte API-Meldungen, Parameter,
HTML-Escaping, Statuscodes, Adresspräfixe und deutsche Zahlen-/Tabellenbedienung.
Der breite Browserlauf prüft zusätzlich sichtbare Sprachreste und die deutsche
DataTables-Ausgabe. Tokenfehler/-erfolg und abgeschlossener Import werden mit
englischen API-Antworten an den konkreten Requests simuliert; es werden keine
echten Zugangsdaten verwendet, Konten angesprochen oder Katalogimporte gestartet.
Die separate alte Editor-Testseite liefert nun explizit UTF-8, damit ihr
deutscher Knopftext korrekt im Browser ankommt.

Der vollständige Windows-Lauf und die Linux-CI ergänzen einander. Nur der
Backup-Symlinktest kann unter Windows beim oben beschriebenen fehlenden
Betriebssystemrecht ausfallen beziehungsweise explizit übersprungen werden;
die Linux-CI führt ihn vollständig aus. Die aktuellen Nachweise stehen im
[Logbuch](../logbook.md); ältere Messungen gelten nur für ihren damaligen Stand.
Die echten Browserläufe verwenden Windows/Edge und isolierte synthetische Daten.

```powershell
poetry run pytest brick_manager/tests/test_german_ui.py -q
node --test tests/js/*.cjs
poetry run python tests/browser/app_shell_smoke.py
```

## Farbgruppen und visuelle Identität

Der Setdetail-Browserlauf verwendet nun auch tatsächliche lokale Teilebilder
als Vorschau-Schaltflächen. Ohne diese Bilder blieb die zusätzliche Tab-Station
im bisherigen Fixture unbemerkt. Neue Desktop-/390-Pixel-Prüfungen reproduzieren
zunächst den Fokus auf dem Bild und prüfen danach Tab/Umschalt+Tab direkt zwischen
Mengen, übersprungene versteckte/geschlossene/deaktivierte/schreibgeschützte
Felder, unveränderten Speicherstand bei bearbeitetem Entwurf, Tab-Tastaturvarianten
sowie unveränderte Browser-Shortcuts/IME-Eingaben. Die beiden Randfälle verlassen
die Mengenfolge regulär; Bildvergrößerung per Tastatur bleibt nutzbar. Die
bisherigen Save-/Retry-/Listenrückkehr-Prüfungen laufen im selben Browserlauf.

`test_set_detail_colors.py` prüft gruppierte Zugehörigkeit regulärer, Ersatz-
und Minifigurenteile, vollständige/abweichende Zeilen, transparente und ungültige
RGB-Werte sowie fehlerhafte Formularentwürfe ohne Mengenänderung. Die neuen
Verhaltensfälle wurden zunächst ohne Gruppen, Zustände und Farbmuster rot
nachgewiesen. Ein anfänglicher `NULL`-RGB-Test wurde an die tatsächliche
NOT-NULL-Spalte angepasst (leere Zeichenkette als ungültiger Katalogwert).

Weitere Fälle rendern die aktuelle Detailvorlage mit dem älteren
JSON-Lesemodell ohne `color_hex`: Schwarz, Bright Green, Dark Bluish Gray,
Kleinbuchstaben sowie ungültige RGB-Werte (auch genau sechs Zeichen mit
Nicht-Hexzeichen). Vor der Korrektur fehlten bei
allen vier gültigen Werten die Farbstile; danach sind Gruppenüberschrift und
Zeilen korrekt eingefärbt, während ungültige Werte beim Ersatzmuster bleiben.

`tests/browser/visual_identity_smoke.py` prüft mit synthetischer Sammlung und
isolierter Test-App sechs Seiten bei 1440/390 Pixeln, mobile Navigation,
sichtbaren Tastaturfokus und lokale Assets. Ein zusätzlicher echter Browserablauf
kontrolliert Farbmuster, sofortige Zeilen-/Gruppenzustände, Einklappen, Suche,
Wiederöffnen fehlerhafter Eingaben sowie Speichern/Neuladen. PNG-Nachweise und
Banner-/Icon-Exporte liegen unter `BRICK_VISUAL_ARTIFACTS`. Optional liefert
`BRICK_VISUAL_CDN_CACHE` nach SHA-256 der URL benannte unveränderte CDN-Dateien,
damit wiederholte Viewportwechsel nicht an externen CSS-/Font-Timeouts hängen.
Ohne Cache werden diese Abhängigkeiten regulär abgerufen.

Das ist keine vollständige WCAG-Abnahme, kein Nutzertest mit Personen und kein
Test des Produktionsservers. Die bestehenden Setdetail-/PDF-Browserläufe
prüfen zusätzlich Filter-/Positionsrückkehr, Retry, Minifiguren und Downloads.

## Container-Sicherheitsregressionen

`test_release_gate.py` prüft drei Verträge: echte Pytest-Ausführung vor dem
Veröffentlichungsjob, Aktualisierung geerbter Laufzeitpakete ohne CI-Layer-Cache
und fehlschlagende Trivy-Prüfung mit weiter hochgeladenem SARIF-Bericht.
Die letzten beiden Fälle scheiterten vor der Korrektur an fehlender Runtime-Stufe
bzw. fehlendem Fehler-Exitcode. Diese Konfigurationstests ersetzen keinen
tatsächlichen Image-Scan. Am 22. November 2026 ergab derselbe lokale Trivy-Scanner
0.76.2 für das alte Image 32 Paketbefunde und für den frisch gebauten Kandidaten
0; die originalen JSON-Berichte wurden als Security-Nachweise aufbewahrt.

## Befehle

```powershell
# Ein fokussierter Test ohne die globale Coverage-Schwelle
poetry run pytest --no-cov -q brick_manager/tests/test_client_api.py

# Vollständige konfigurierte Suite einschließlich Coverage-Gate
poetry run pytest -q

# Nur nicht langsame Tests
poetry run pytest -q -m "not slow"

# JavaScript-Unit-Tests (Node.js 18+)
node --test tests/js/quantity_navigation.cjs
```

Die globale Coverage-Schwelle beträgt derzeit 60 Prozent. Sie ist ein Release-Gate, nicht der Nachweis ausreichender Testtiefe für jede risikoreiche Funktion. Messwerte werden nur nach einem erfolgreichen vollständigen Lauf dokumentiert; historische Messungen stehen unter `docs/history/`.

Letzter erfolgreicher vollständiger Lauf: 22. November 2026, lokal im Linux-Devcontainer/Python 3.12:
700 bestanden, 0 fehlgeschlagen,
0 übersprungen, 75,45 % Gesamt-Coverage. Die bekannten Windows-Grenzen aus dem
Lauf vom 21. November (Symlinkrechte und Linux-Interpreter im gemeinsamen
Workspace) bleiben Umgebungsfragen und wurden nicht durch Testskips verdeckt.

## Setdetails und kontexterhaltende Rückkehr

`test_set_detail.py` prüft die direkt adressierbare HTML-Seite, die unveränderte
Legacy-JSON-Antwort, getrennte physische Kopien und ID-Namensräume, strikt
validierte und atomare Änderungen, Rücksprungziele, globale Sortierung und
ungültig gewordene Ergebnisseiten. Auch kopieneigene Minifigurenteile ohne
passende Figur sowie deren Eigentumsgrenzen werden isoliert geprüft.

```powershell
poetry run pytest --no-cov -q brick_manager/tests/test_set_detail.py brick_manager/tests/test_ui_contracts.py
node --test tests/js/*.cjs
```

Der zusätzliche Browserlauf benötigt Playwright und einen installierten
Chromium-Browser. Er startet ausschließlich die gemeinsame Testanwendung mit
temporärer SQLite-Datenbank:

```powershell
$env:BRICK_BROWSER_CHANNEL = 'msedge' # Optional, sonst Playwright-Chromium
poetry run python tests/browser/set_detail_smoke.py
```

Vier umfangreiche Abläufe prüfen Rückkehr von Seite 2 mit Filtern/Sortierung,
mehrfaches Speichern ohne Seitenwechsel, echte beobachtete BFCache-Rückkehr mit
aktuellen Werten, Tastatur und 390 Pixel, Netzwerkfehler/Retry, Entwürfe beim
Verlassen und vollständige Sammeländerungen einschließlich ausgeblendeter
Minifigurenteile. Der automatisierte Lauf blockiert externe Ressourcen über
Chromium-Auflösung. Ein zusätzlicher visueller 390-Pixel-Check verwendete die
echte festgelegte Bootstrap-CSS; auch dort überlief keine Seite den Bildschirm.
Eine Prüfung auf echtem iPad, Safari oder mit Screenreader wurde nicht ausgeführt.

## PDF-Setetiketten

`test_set_label_contracts.py` und `test_set_label_pdf.py` prüfen 58 Fälle:
tatsächliche PDFs und Druckstatus, Unabhängigkeit von externen Vorlagen und
Arbeitsverzeichnis, A4-Seitenzahlen/-größen, Schnittmaße und Seitenränder,
Sonderzeichen, lange Titel/Boxnummern, eingebettete Bilder mit korrektem Verhältnis,
Cache, fehlende Bilder und Warnungen, begrenzte/fehlgeschlagene HTTP-Abrufe,
ungültige Anfragen, fehlende Kopien, Dateifehler und Transaktions-Rollback.
Die Schnittregressionen messen gemeinsame horizontale Kanten ohne Zwischenraum
und eine bündige linke Schnittkante bei 10 mm für alle MB-4-/Big-Box-Seitenbögen.
`pypdf` ist dafür ausschließlich als Entwicklungsabhängigkeit gelockt; die
Anwendung benötigt weiterhin nur das bereits vorhandene ReportLab/Pillow.
Alle automatisierten Abrufe sind gemockt, Ausgaben und Datenbanken isoliert.

```powershell
poetry run pytest --no-cov -q brick_manager/tests/test_set_label_contracts.py brick_manager/tests/test_set_label_pdf.py
poetry run python tests/browser/set_label_smoke.py
```

Der Browserlauf benötigt wie der Setdetailtest Playwright und Chromium/Edge.
Er prüft alle drei echten PDF-Downloads gegen die erzeugten Dateien, Seitenzahlen,
Bildwarnung, sichtbare Fehlermeldung mit Retry, Druckstatus und unveränderte
Filteradresse. Externe Ressourcen sind blockiert. Zusätzliche lokale PDFs aller
drei Formate mit dem Setbild 71486-1 wurden über Poppler gerendert und visuell geprüft. Ein
physischer Druck wurde nicht ausgeführt.

## Erwartete Nachweise

Die aufgabenbezogenen Lagerseiten werden durch
`brick_manager/tests/test_warehouse_pages.py` geprüft: getrennte Formularmengen,
aktive Navigation, eindeutige HTML-IDs, gleichbleibendes Sitzungstoken und
deaktivierte Einstiege. `tests/browser/warehouse_pages_smoke.py` prüft die
Seitenübergänge und sichtbaren Formularzustände gegen eine isolierte Testanwendung.
Ausführung mit Playwright und Chromium:

```powershell
poetry run python tests/browser/warehouse_pages_smoke.py
# Alternativ einen installierten Chromium-Browser verwenden:
$env:BRICK_BROWSER_CHANNEL = 'msedge'
poetry run python tests/browser/warehouse_pages_smoke.py
```

`BRICK_BROWSER_SCREENSHOT` kann einen dauerhaften Screenshotpfad vorgeben.
Ohne diesen Parameter liegen Screenshots im temporären Arbeitsverzeichnis.
Das ist kein Test der Produktivdatenbank; die Testanwendung startet keine
Produktivmigrationen und keinen Produktionsscheduler.

- Routen: Status, stabiler HTML-/JSON-Vertrag, ungültige Eingaben, fehlende Ressource und resultierender Datenbankzustand.
- Services: fachliches Ergebnis und exakter externer Request, inklusive Timeout- und Fehlerverhalten.
- Modelle und Migrationen: Constraints, Beziehungen, Kaskaden sowie wiederholbare Upgrade-Pfade.
- Datei-/Label-/Cache-Logik: temporäre, deterministische Ausgaben und Bereinigung bei Fehlern.

Die Box-Label-Regressionstests prüfen PDF-Ausgaben auch bei fehlenden
Katalogeinträgen und unveränderte Lagerkennungen mit Leerzeichen beim Download
und bei der Druckbestätigung. Fehlende Katalogdaten werden auf dem Label
ausgewiesen und protokolliert; nur eine tatsächlich fehlende Box liefert 404.
Für das Avery-Raster (70 × 37 mm, 3 Spalten, 8 Reihen) prüfen die Layouttests
mindestens 5 mm Abstand von Text, Bildern und Boxnummernkreis zu den
Schnittkanten sowie kollisionsfreie Text-/Bildbereiche bei langen Namen,
schmalen und breiten Bildern und bis zu sechs sichtbaren Teilen pro Label.
Beim Drucken A4 und 100 % / tatsächliche Größe ohne Seitenanpassung wählen.
Die X-/Y-Korrektur verschiebt nur den gesamten Bogen; sie korrigiert keine
Skalierung oder abweichende Etikettenabstände.

Für den quadratischen QR-Bogen prüfen `test_warehouse_qr_pdf.py`,
`test_warehouse_qr_targets.py` und `test_warehouse_qr_print.py` unter anderem
das A4-Raster, den weißen Rand des QR-Codes, die Auswahl aus aktuellen und
historischen Lagerplätzen und den Seitenwechsel nach dem letzten Feld.

```powershell
poetry run pytest --no-cov -q brick_manager/tests/test_storage_route_contracts.py brick_manager/tests/test_label_service_contracts.py
```

Tests dürfen keine realen Rebrickable- oder Brickognize-Endpunkte aufrufen. Die Anzahl gesammelter Tests ersetzt keine fachliche Assertion oder Coverage-Bewertung.

Der Regressionstest `test_manual_entry_contracts.py` prüft beim manuellen
Speichern den Erhalt bestehender Lagerplätze, Cache-Invalidierung und
wiederholtes Absenden ohne Duplikate. Mit 40 vorhandenen Lagerplätzen
erlaubt er höchstens vier SQL-Anweisungen für einen neuen Eintrag und
schließt Inventartabellen-Abfragen sowie Updates vorhandener Plätze aus.
Das ist eine Prüfung des Abfrageaufwands, keine Browser-Laufzeitmessung.

## Lagerabnahme vom 15. November 2026

Letzter vollständiger Lauf nach den Lagerkorrekturen: **518 bestanden,
0 fehlgeschlagen, 0 übersprungen, 71,34 % Gesamt-Coverage**. Alle konfigurierten
Tests einschließlich Branch-Coverage wurden mit `poetry run pytest -q` ausgeführt.
Die fokussierten Lagerdateien enthalten Alt-/Neuschema-, Mengen-, Reservierungs-,
Stapel-/Flächen-, History-/Bedarfs- und HTTP-Vertragsprüfungen. Die vollständige
Kriterienzuordnung steht in der [Lagerabnahme](../plans/storage-acceptance.md).

```bash
poetry run pytest --no-cov -q brick_manager/tests/test_storage_migration.py brick_manager/tests/test_storage_moves.py brick_manager/tests/test_storage_structure.py brick_manager/tests/test_warehouse_contracts.py brick_manager/tests/test_storage_legacy_compatibility.py brick_manager/tests/test_part_history.py brick_manager/tests/test_storage_suggestions.py
node --check brick_manager/static/js/warehouse.js
node --test tests/js/quantity_navigation.cjs
```

Der Node-Harness registriert mehrere Eventlistener wie ein echter Browser;
8 Tests prüfen Tab-Navigation und den unabhängigen Enter-Speicherpfad.

Optionaler echter Browserlauf (Playwright und Chromium einschließlich ihrer
Systembibliotheken in einer Entwicklungsumgebung bereitstellen):

```bash
poetry run python tests/browser/warehouse_smoke.py
```

Für die ausgeführte Abnahme lagen die Werkzeuge außerhalb der Projektumgebung:

```bash
PYTHONPATH=/tmp/brick-browser PLAYWRIGHT_BROWSERS_PATH=/tmp/brick-browser-cache poetry run python tests/browser/warehouse_smoke.py
```

Dieser Lauf bestand 8 repräsentative Abläufe mit 0 JavaScript-Fehlern. Er startet
nur die isolierte Test-App mit temporärem/in-memory SQLite, verwendet aktiven
CSRF-Schutz und fängt externe Requests ab. Er prüft reale Formulare einschließlich
Stapel, loser Auflage, Magazinunterteilung, Zählung, bestätigter Teilumbuchung,
Archivhinweis, Kategoriestandard, schmalem Viewport und Tastaturfokus. Er verwendet
keine echten Lagerdaten und ersetzt keine Vor-Ort-Prüfung von Maßen/Lasten.

### Startup-Regression: verschachtelte SQLite-Pfade

Der anschließende vollständige Lauf vom 15. November 2026 nach der
Startup-Korrektur bestand **521 Tests**, ohne Fehler oder übersprungene Tests,
mit **71,34 % Gesamt-Coverage**. Zusätzliche Fälle prüfen fehlende
Unterverzeichnisse für relative/absolute Pfade, den Erhalt gespeicherter Daten
bei Wiederholung sowie den regulären Flask-CLI-Loader in einem isolierten
Prozess mit temporärer SQLite-Datei. Scheduler-Ausführung und `.env`-Laden sind
in diesem Startup-Test deaktiviert; die vorhandene Bestandsdatenbank wird nicht
geöffnet.

### Unveränderliche Migrationen und Formatter

Nach der Wiederherstellung der Originalmigration und Absicherung der mutierenden
Hooks bestand der vollständige Lauf vom 15. November 2026 **529 Tests**, ohne
Fehler oder übersprungene Tests, mit **71,34 % Gesamt-Coverage**. Sechs zusätzliche
Regressionen prüfen echte explizite Ruff-Aufrufe auf einer angewendeten Migration
und die Dateiauswahl der vier mutierenden Pre-commit-Hooks. Die gespeicherte
Prüfsumme wird bei diesem Verfahren nicht verändert; semantische Änderungen an
einer angewendeten Datei bleiben durch die bestehenden Migrationsprüfungen gesperrt.

### Bestehende Lagerzuordnungen in der Übersicht

Der vollständige Lauf vom 15. November 2026 nach der Sichtbarkeitskorrektur
bestand **534 Tests**, ohne Fehler oder übersprungene Tests, mit **71,58 %
Gesamt-Coverage**. Fünf Regressionen in `test_warehouse_legacy_overview.py`
prüfen lesende Gruppenprojektion ohne erfundene Behälter, mehrdeutige Fachlabels,
die Zuordnung genau einer bestehenden Zeile und konservative Stellflächen-/
Passaussagen bei Altbelegung. Alle fünf schlugen vor der Korrektur fehl.

Zusätzlich liefen `tests/browser/warehouse_smoke.py` und
`tests/browser/warehouse_legacy_smoke.py` erfolgreich auf isolierten Testdaten.
Der neue Browserlauf prüft vorhandene Inhalte trotz null physischer Einheiten,
Nummernsortierung, unbekannte Mengen, Notizen, fehlende Fundorte, Textsicherheit,
die tatsächliche Zuordnung über das Formular und Darstellung bei 1365/390 Pixeln.
Aufruf mit derselben oben dokumentierten Playwright-Umgebung; keine echten
Sammlungsdaten werden durch diese Browsertests verändert.

### Teilevorschau und Spaltenrichtung

Nach Ergänzung der Teilevorschau und der Spaltenrichtung bestand der vollständige
Lauf am 15. November 2026 **534 Tests**, keine Fehler/Skips, **71,59 % Coverage**.
Der erweiterte `warehouse_legacy_smoke.py` prüft Vorschautexte und die echten
Kartenkoordinaten: unten nach oben, danach nächste Spalte, Änderung der Zeilenzahl
und die alternative aufsteigende Listenansicht. Beide Browser-Smokes bestanden.
Externe Bildrequests werden dabei abgefangen; die Erreichbarkeit des Bildanbieters
ist damit nicht geprüft. Der Backend-Vertrag prüft die übertragene Katalogbild-URL.

### Inventarbilder und expliziter Etiketten-Neudruck

Abschließender Gesamtlauf am 15. November 2026: **549 bestanden**, keine Fehler
oder Skips, **72,06 % Coverage**. Die 15 Fälle in
`test_label_reprint_queue.py` prüfen getrennte Vormerkung/Druckstatus,
Gruppierung, stabile Behälter-IDs, wiederholte/veraltete Bestätigung,
gezieltes Entfernen veralteter Vormerkungen, ungültige Eingaben, CSRF und
Inventarbilder bei fehlendem Teile-Stammbild. Der fokussierte Lauf verwendet
`--no-cov`; der Gesamtlauf erfüllt die bestehende Coverage-Schwelle.

Alle drei Browserläufe bestanden:
`warehouse_smoke.py`, `warehouse_legacy_smoke.py` und
`warehouse_labels_smoke.py`. Der neue Lauf lädt ein echtes Bild aus einer
lokal abgefangenen Inventarbild-URL, markiert über die echte Checkbox,
wechselt zur Druckseite, simuliert einen fehlgeschlagenen PDF-Download,
erzeugt danach ein echtes PDF und bestätigt den Druck über das Formular.
Neuladen vor der Bestätigung erhält die Vormerkung. Nur externe Bildzugriffe
der serverseitigen PDF-Erzeugung werden mit einem lokalen Bild ersetzt;
Bootstrap wird bei abgefangenen externen CDN-Requests ausdrücklich gestubbt.
Der Test nutzt ausschließlich eine wegwerfbare Testdatenbank mit aktivem CSRF.

### Fachweise Datenabfrage und Inventarbildindex

Abschließender Lauf am 15. November 2026: **553 bestanden**, keine Fehler oder
Skips, **72,24 % Coverage**. Drei zusätzliche Übersichtstests prüfen die fachweise
Antwort, weiterhin globale Zähler, zurückgestellte ungeklärte Inhalte,
Nachladen dieser Inhalte, leeres Fach ohne Bildabfrage und explizite Gesamtansicht.
Ein zusätzlicher Migrationstest erhält Inventar- und Lagerzeilen, wiederholt den
Indexschritt und prüft `EXPLAIN QUERY PLAN` auf die Nutzung als Covering Index.
Die vorhandenen Startup-/Frischdatenbanktests berücksichtigen jetzt drei
journalisierte Migrationsartefakte.

Alle drei Playwright-Abläufe bestanden mit dem fachweisen Vertrag. Der volle
Ablauf wurde nach Absicherung des laufenden Fachwechsels erneut erfolgreich
geprüft: Archivaktionen sind bis zum Abschluss des Fachwechsels deaktiviert.
Der Legacy-Lauf prüft weiterhin die zuletzt gewählte Fachauswahl und lädt
ungeklärte Inhalte erst beim Öffnen. Externe Zugriffe bleiben in diesen
isolierten Tests abgefangen.

Messung auf einer konsistenten Kopie der Entwicklungsdatenbank: ursprüngliche
vollständige Aufbereitung **14,078 s**, davon **13,532 s** Inventarbild-SQL.
Mit neuem Index: fachweise Aufbereitung inklusive JSON **0,064 s / 243.129 Byte**,
187 sichtbare Inhaltszeilen bei insgesamt 2.935; vollständige Ansicht
**0,292 s / 3.239.918 Byte**. Das sind lokale Messungen derselben Sammlung,
keine garantierten Antwortzeiten auf anderen Systemen. Gemessen wurde rein
lesend ohne Bilddownloads; die Kopie erhielt vorher ausschließlich den Index.

Am anschließend neu gestarteten Entwicklungsserver wurden HTTP 200 und
**222.120 Byte** für die fachweise Antwort gemessen: erster Aufruf **0,635 s**,
Folgeaufrufe **0,349 s / 0,379 s**. Der globale Zähler blieb bei 2.935. Diese
Messung schließt HTTP-Übertragung über localhost ein; die kompakte
Flask-Serialisierung erklärt den Unterschied zur Bytezahl des obigen
Standalone-JSON-Vergleichs.

Die explizite vollständige HTTP-Antwort benötigte auf dem eingebundenen
Dateisystem weiterhin **17,361 s / 2.981.187 Byte**. Sie wird beim Start nicht
mehr angefordert. Die lokale Kopie allein ist deshalb kein Nachweis für die
Geschwindigkeit der Gesamtansicht auf diesem Dateisystem.

### Prüfung vor lokalem Commit und main-Übernahme

Der vollständige Lauf vom 15. November 2026 einschließlich der Regression für
Startplatzhalter und versionierte Script-URL bestand **554 Tests**, keine Fehler
oder Skips, **72,24 % Coverage**. Die Fixture-Konfiguration bindet importierte
Anwendungsmodule an eine temporäre SQLite-Datei; die vorhandenen Live-Daten
werden nicht als Testdatenbank verwendet. Alle anwendbaren Pre-commit-Hooks,
projektweites BasedPyright und JavaScript-Syntaxprüfungen bestanden ebenfalls.
Browser- und Build-Nachweise der vorherigen Arbeit wurden dabei nicht wiederholt.

### Paketbuild für den zusammengeführten Stand

Commit `4c8bcea` wurde mit `poetry check --lock` geprüft: erfolgreich, lediglich
bestehende Poetry-Hinweise zur älteren Metadatenstruktur. Wheel und Quellpaket
wurden aus einem sauberen `git archive` dieses Commits unter `/tmp` gebaut.
Der zunächst im eingebundenen Workspace gestartete Paketbuild wurde wegen der
langsamen Dateisystemzugriffe beendet und durch diesen reproduzierbaren
Build ohne Laufzeitdateien ersetzt. Beide Artefakte sind erfolgreich:

- `brick_manager-0.0.1-py3-none-any.whl`: 99 enthaltene Pythondateien kompilierbar;
  beide geprüften Migrationsartefakte bytegleich zum Commit.
- `brick_manager-0.0.1.tar.gz`: README und neue Indexmigration enthalten.

Beide Archive enthalten weder Datenbankdateien noch `.env`. Keine Anwendung
wurde für diese Prüfung gestartet und keine Live-Datenbank geöffnet.
In der aktuellen Arbeitsumgebung ist weder Docker noch Podman/BuildKit
verfügbar; ein tatsächlicher Containerbuild ist lokal daher nicht nachgewiesen.
Für diesen Commit existierte zum Prüfzeitpunkt kein GitHub-Actions-Lauf, weil
der entfernte `main` noch auf `845921b` stand. Ein Push auf `main` startet laut
`.github/workflows/docker-image.yml` auch die Veröffentlichung des Docker-Images.
Diese Veröffentlichung braucht eine ausdrückliche Freigabe; lokale Paketbuilds
sind kein Nachweis für einen erfolgreichen GitHub-/Multiarch-Dockerbuild.

### GitHub-Prüfung nach freigegebenem Push

Für Commit `c6b4b0e` wurden nach ausdrücklicher Push-/Publikationsfreigabe alle
relevanten Workflows erfolgreich abgeschlossen:
[Python-Tests](https://github.com/Kornhaas/Brick_Manager/actions/runs/43744852911),
[Pylint](https://github.com/Kornhaas/Brick_Manager/actions/runs/43744852642),
[Codacy](https://github.com/Kornhaas/Brick_Manager/actions/runs/43744852831) und
[Docker](https://github.com/Kornhaas/Brick_Manager/actions/runs/43744852562).
Docker baute/veröffentlichte beide Zielarchitekturen, prüfte Start/Health im
isolierten CI-Container und schloss den Trivy-Job erfolgreich ab. Der bestehende
Pylint-Workflow behandelt Hinweise nicht als Buildfehler. Der „Deploy“-Job ist
lediglich eine Benachrichtigung mit manuellen Deployment-Anweisungen.
Der Pre-push-Hook bestand nochmals 554 Tests mit 72,24 % Coverage.
Keine Live-Daten oder bestehenden Anwendungsserver wurden dafür verändert.

### Erste Architektur-/Usability-Welle

Die neuen Python-Regressionen in `test_collection_hardening.py` reproduzierten
zunächst 13 Fehler bei Tabellen-ID-Kollisionen, Batches, Setlisten und Filtern;
weitere Skalartests reproduzierten sechs Fehler durch Trunkierung/Typverwechslung.
Die 13 Backup-Tests in `test_backup_service.py` führen echte SQLite-WAL-Fälle aus
und extrahieren ausschließlich die zwei Scheduler-Wrapper aus dem AST, ohne die
Produktiv-App zu importieren. Quelle, Rotation, Symlinks, Kollisionen und
Fehlerisolation werden mit temporären Dateien geprüft.

JavaScript-Prüfung ohne zusätzliche npm-Abhängigkeiten:

```bash
node --test tests/js/*.cjs
```

Der ausgeführte Lauf bestand **25 Prüfungen**, darunter vorhandene Navigation,
13 neue Speicherszenarien, drei Katalog-Renderingfälle und der Dashboard-Controller.
Letzterer prüft mehrere Zusicherungen in einem Harness: serialisierte Writes,
neueste Absicht, Typidentität, Dezimalfehler, Server-Clamping, Retry und Rücknahme
während eines laufenden Saves. Rote Fälle wurden vor der jeweiligen Korrektur
nachgewiesen.

Zusätzlicher isolierter Browserlauf:

```bash
PYTHONPATH=/tmp/brick-browser PLAYWRIGHT_BROWSERS_PATH=/tmp/brick-browser-cache poetry run python tests/browser/collection_hardening_smoke.py
```

Er bedient echte Dashboard-Eingaben mit kollidierenden Datensatz-IDs und
kontrolliert verzögerten Antworten, Netzfehler/Retry, Dezimalprüfung, tatsächliche
Datenbankänderung und den unveränderten anderen Bestand. Externe DataTables-
Initialisierung wird bewusst gestubbt; der neue native Mengencontroller läuft
real. Zwei weitere isolierte Chromium-Prüfungen der Setpflege bestätigten
Mengen/Bulkabschluss und wörtliche Katalogdarstellung mit abgefangenen Requests.
Das sind automatisierte DOM-Prüfungen, keine Nutzertests mit Personen.

Synthetischer Setlistenvergleich mit 30 Sets und 6.000 Teilezeilen: zuvor 6.000
Teileobjekte/10 Queries/0,1891 s, danach 0 Teileobjekte/9 Queries/0,0979 s.
Je ein isolierter Lauf, kein Live-Benchmark und keine garantierte Latenz.
Die dauerhaft zugesicherte Regression prüft unveränderte Summen ohne geladene
Inventarobjekte, nicht eine fragile Zeitgrenze.

`test_release_gate.py` scheiterte zunächst am auskommentierten Pytest-Schritt im
Docker-Testjob. Der Schritt wird jetzt vor dem abhängigen Veröffentlichungsjob
ausgeführt. Diese Welle löst keine Remote-Pipeline oder Image-Publikation aus;
deren tatsächliches Ergebnis ist damit noch nicht geprüft.

Abschließender Gesamtlauf dieser Welle am 15. November 2026 nach dem CI-Gate-Fix:
**589 bestanden, 0 fehlgeschlagen, 0 übersprungen, 73,06 % Coverage**.
Projektweites Ruff und BasedPyright sowie Formatprüfung (108 Pythondateien)
bestanden. Wheel und Quellpaket wurden aus einem isolierten Quellbaum
(Commitbasis plus Arbeitsdiff und neuen Quelldateien) gebaut; neue Services und
Controller sind enthalten, alle enthaltenen Pythondateien kompilieren und keine
Datenbank oder `.env` liegt im Paket. Der lokale Paketbuild prüft keinen
Multiarch-Container und löst keine CI-Veröffentlichung aus.

## Einlagern aus dem Scanner-Client

`poetry run pytest --no-cov -q brick_manager/tests/test_client_api.py brick_manager/tests/test_client_api_error_contracts.py brick_manager/tests/test_label_reprint_queue.py`
prüft unter anderem die Nummernsuche über Legacy- und gestapelte physische
Boxen, eine inzwischen belegte Nummer und die wiederholbare Druckvormerkung
in beiden Formaten mit isolierter SQLite-Datenbank.

## BrickLink-Zuordnung

`poetry run pytest --no-cov -q brick_manager/tests/test_client_api.py -k bricklink`
prüft den Offline-Fall 18929c02, lokale Priorität, Authentifizierung, eindeutige
und unsichere Treffer sowie API-Ausfälle mit simulierten HTTP-Antworten.

Der Routentest `test_category_shelves_rank_distinct_other_parts` prüft die leere Liste, eindeutige Teilenummern, die Kategoriegrenze, Mengenfilter und die Reihenfolge der drei Kategoriefächer.


## Trivy-Protokoll

`poetry run pytest brick_manager/tests/test_release_gate.py` prüft die Bindung an
das gebaute Image, die verpflichtende Prüfung und die Ausgabe mit und ohne
Korrekturversion. Einen vorhandenen Bericht mit
`python scripts/trivy_report.py trivy-results.sarif` auswerten. Der Scanner
entscheidet über den Erfolg des Jobs, die Anzeige wertet nur dessen Bericht aus.

Die Container-Starttests prüfen denselben Build-Digest wie der Security-Scan.
Der Coverage-Upload verarbeitet das Testartefakt in einem separaten Job mit
OIDC-Berechtigung.
