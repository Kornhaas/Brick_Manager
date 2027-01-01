# Projektlogbuch

## 2026-12-27 – Turm- und Boxabgleich mit main zusammengeführt

Die [Lagerplatzschnittstelle](guides/set-location-api.md) führt Turmabgleich
und Fehlteile je Setbox mit den vorhandenen Funktionen für Fachfotos und
Druckvormerkungen zusammen. Bestehende Teileboxrouten bleiben erhalten.
63 gezielte API-Tests mit isolierter SQLite-Datenbank sowie Ruff und die
Formatprüfung bestanden. Der lokale stdio-Test konnte den mit uv gestarteten
Prozess wegen fehlender Schreibrechte im Cache nicht starten.

## 2026-12-27 – Boxnummer und Etikett im Scanner-Client

Die [Desktop-API](architecture/software-design.md#boxnummer-und-etikett-beim-einlagern)
schlägt die kleinste freie Boxnummer im gewählten Fach vor. Beim Speichern
prüft sie einen übernommenen Vorschlag erneut und speichert eine optionale
Druckvormerkung im selben Vorgang. In der [Lageranleitung](guides/warehouse.md#etiketten-zum-neudruck-vormerken)
stehen beide Formate und der Weg zur Druckliste. Eine Datenbankmigration ist
für die zusätzlichen API-Aufrufe nicht erforderlich.

Auf dem Stand von `main` wurden 51 gezielte Server-Tests mit isolierter
SQLite-Datenbank und der JavaScript-Test zur Formatauswahl ausgeführt. Der
Qt-Dialog wurde lokal für Vorschlag, Fachwechsel, manuelle Eingabe,
Etikettenwahl und Ausfall der Abfrage geprüft. Eine Prüfung am laufenden
Scanner und am Produktivserver steht aus.

## 2026-12-14 — Turmabgleich und Inventarauskunft über MCP

Codex kann abgelesene Etiketten einem Turm zuordnen und für eine einzelne Setbox
fehlende Haupt- und Ersatzteile getrennt ausgeben. Für Teileboxen stehen eine
Inhaltsliste und ein Vergleich mit gezählten Mengen zur Verfügung. Beide Wege
unterstützen vorhandene Lagerdaten ohne Schemaänderung. Der
[API-Vertrag](guides/set-location-api.md) beschreibt Beobachtungen,
Mehrdeutigkeiten, unbekannte Mengen und die Bestätigung vorgeschlagener Umzüge.

Die Produktions-API lieferte lesend elf Boxen für Turm 28. Mit diesen
Platzangaben und einer isolierten Datenbank bestätigte der registrierte
MCP-Adapter über die neue Flask-Route Box 479 und Box 480 gemeinsam auf
Position 4. Die Änderungsliste war leer. Die lokale Testsuite meldete 1001
bestandene und einen übersprungenen Test. Der separate MCP-Transporttest
bestand ebenfalls. Die neuen Endpunkte wurden lokal geprüft.

## 2026-12-14 — Setboxen mit Codex umräumen

Die Lagerplatz-API sucht Boxen und bereitet bestätigbare Umzüge vor. Vor und bei
der Übernahme prüft sie den Platz aller betroffenen Boxen. Ein gespeicherter
Beleg macht einen wiederholten Aufruf eindeutig. Der lokale MCP-Adapter verwendet
einen eigenen Schlüssel. Anleitung, Berechtigungen und Tabellenvertrag stehen in
[Setboxen per API und Codex umräumen](guides/set-location-api.md) und im
[Datenbankschema](reference/database-schema.md).

Auf temporären Datenbanken wurden Migration, konkurrierende Bestätigungen,
Rollback nach einem Schreibfehler und Zugriffsgrenzen geprüft. Der hier für
Codex registrierte Prozess hat über stdio und die echte Flask-API einen
Beispielumzug angezeigt, eine unbestätigte Übernahme abgewiesen, den bestätigten
Plan angewendet und beim Wiederholen denselben Beleg geliefert. Der laufende
Server antwortete beim Lesen des neuen Pfads vor der Bereitstellung mit 404.
Die Migration lief zweimal auf einer separaten Sicherungskopie mit 478 Setboxen.
Alle Boxzeilen und die 61 bekannten Fremdschlüsselmeldungen waren anschließend
identisch, der SQLite-Integritätstest ergab `ok`.

## 2026-12-14 — QR-Etiketten für die Lagerverwaltung

Auf Avery L7131-10 lassen sich die Fächer eines Regals in einem Arbeitsgang
beschriften. Teileboxen und Türme sind einzeln oder gemeinsam innerhalb ihrer
Etikettenart wählbar. Der Druck verwendet die vorhandenen Lagerdaten und
berücksichtigt begonnene Bögen. Die [Lageranleitung](guides/warehouse.md)
beschreibt die Auswahl und die Druckeinstellungen.

Mit einer isolierten Datenbank wurden alle drei PDF-Downloads in Edge auf
390 Pixel Breite geprüft, einschließlich Tastaturbedienung und Seitenwechsel
nach Feld 96. Aus mit 300 dpi gerasterten PDF-Seiten wurden Fach-, Boxplatz-
und Turmcode einschließlich Umlaut und führender Nullen zurückgelesen.
Die Druckpositionen wurden digital geprüft. Ein physischer Probedruck steht aus.

## 2026-11-29 — Schreibgeschützter Katalogabgleich im Creator

Die bestehende Sammlung wurde für den ausdrücklich gewünschten Creator-Vergleich ausschließlich
über SQLite-URI `mode=ro` und `PRAGMA query_only=ON` gelesen. Schema der verwendeten
Referenztabellen mit den Modellen abgeglichen. Das Beispiel `6677-1` ist als „Motocross Racing“
vorhanden; die Inventarversionen 1 und 2 enthalten jeweils ein `4480c01` in Katalogfarbe 1.
Dies bestätigt einen Nummern-/Setkandidaten für die eingebettete Motorradkomponente, nicht
deren geometrische Gleichheit oder einen vollständigen Modell-/Setmengenabgleich.

Der Adapter und seine Regressionstests liegen im separaten Creator-Projekt. Kein Manager-Code,
Schema, Produktivbestand, Besitz-/Lagerdatensatz oder Zugangsschlüssel wurde geändert. Die App
wurde nicht gestartet, keine Migration oder Synchronisation ausgeführt. Deshalb waren keine
Manager-Laufzeittests erforderlich; die betroffene Integrationsreferenz wurde aktualisiert.
Die reine-Lese-Grenze und ein verweigerter Schreibversuch werden gegen eine isolierte
Creator-Testdatenbank geprüft; gegen die Sammlung wurden nur SELECT/Schema-Leseabfragen ausgeführt.

## 2026-11-29 – Community-Unterlagen und MIT-Lizenz

**Ergebnis und Grund:** Die vorbereiteten deutschen Beitragsregeln,
Verhaltens- und Barrierefreiheitshinweise werden zusammen mit drei Issue-
Formularen und der PR-Vorlage integriert. `SECURITY.md` nennt den privaten
Meldeweg und verweist auf die gepflegte Sicherheitsreferenz. Der API-Bearer-Key
wird nicht als Schutz der gesamten Weboberfläche dargestellt; keine neuen
pauschalen Ausschlüsse, akzeptierten Risiken oder Antwortfristen werden
eingeführt. Die private Sicherheitsmeldung ist auf GitHub bereits aktiviert
und wurde erneut geprüft. Der Policy-Resolver erkennt die Root-Richtlinie
für `brick_manager/routes`.

Die ausdrücklich gewählte MIT-Lizenz liegt im Repository und wird in Poetry
angegeben. Docker kopiert den Lizenzhinweis nach `/app/LICENSE`; der vorhandene
Container-Test prüft dessen Inhalt neben dem Gesundheitsendpunkt. README und
zentraler Dokumentationsindex verlinken die Community-Einstiege. Bibliotheks-
unterlagen und sonstige lokale Arbeiten bleiben separat erhalten.

**Prüfgrenzen:** Kein neuer Sicherheits- oder WCAG-Audit, keine Änderung an
Anwendungsrouten, Datenmodell oder Abhängigkeiten und keine Produktivdatenbank-
operation. Sicherheitsreferenz, Docker-Anleitung und Qualitätsplan sind im
selben Paket gepflegt; weitere Architektur-/Schemadokumente sind deshalb
nicht betroffen. Vor der Integration meldete GitHub 28 % Community-Abdeckung;
die Erkennung wird nach dem Merge erneut geprüft. Poetry bestätigt die
Lockdatei und meldet weiterhin die vorhandene veraltete Metadatenstruktur.

**Lokale Verifikation:** Vier Issue-/Kontakt-YAML-Dateien und das Docker-
Workflow-YAML geprüft, Formulare auf eindeutige Feldkennungen und Pflichtfelder
validiert. Elf Markdown-Dateien mit 133 lokalen Verweisen einschließlich
Ankern sowie Lizenz- und Poetry-Metadaten geprüft. Der Resolver findet genau
eine geltende Root-Sicherheitsrichtlinie; keine Richtlinie wurde abgewiesen.

**Integration und GitHub-Erkennung:** [PR #29](https://github.com/Kornhaas/Brick_Manager/pull/29)
ist auf `main` übernommen, Commit `f1c0e1efe2352677177bbde6b27bb20a76e4a6d2`.
Die GitHub-Community-API meldet danach **100 % Abdeckung** und erkennt die
MIT-Lizenz, Beitragsregeln, den eigenen Verhaltenskodex sowie die PR-Vorlage.
Die drei Issue-Formulare und Kontaktkonfiguration liegen am vorgesehenen Pfad.
Die vollständige Linux-PR-Suite bestand mit **839 Tests, 0 übersprungen**,
78,46 % Coverage; der Windows-Pre-Push-Lauf mit 838 Tests und einem ausgewiesenen
Symlink-Rechte-Skip. Die lokalen Community-Dateien entsprechen dem Commit;
Bibliotheksdateien und frühere Logbuchnachweise bleiben erhalten.

**Docker-Abschluss:** Der [main-Lauf 46267600095](https://github.com/Kornhaas/Brick_Manager/actions/runs/46267600095)
ist für denselben Commit vollständig erfolgreich: Tests, Build/Push für
amd64/arm64, Container-Gesundheit mit Datenbankverbindung, Prüfung des
MIT-Hinweises unter `/app/LICENSE`, Sicherheitsscan und Deployment-
Benachrichtigung. GitHub meldet weiterhin 100 % Community-Abdeckung und SPDX
`MIT`. Kein produktiver App-Prozess oder Sammlungsbestand wurde lokal verändert.

## 2026-11-29 – Deutsche Oberfläche und gemeinsame Sammlungsfilter

**Ergebnis und Grund:** Das bisher lokale Sprachpaket wird mit der gewünschten
Angleichung der beiden Sammlungslisten integriert. Navigation, Seiten,
Formulare, Statusanzeigen, Dialoge, dynamische Tabellen und Rückmeldungen sind
deutsch; „Missing Parts“ heißt in Menü, Titel und Seite einheitlich **Fehlteile**.
Originale Katalog-/Farb-/Themennamen und technische API-/Statuswerte bleiben
unverändert. Community-Unterlagen und Quellenbibliothek sind nicht Teil dieses
Pakets und bleiben im ursprünglichen Arbeitsverzeichnis erhalten.

Setpflege und Fehlteile verwenden dieselbe Filterkomponente und gemeinsame
SQL-Auswahl. Beide akzeptieren `390-401;405` einschließlich kopierter Striche,
Listen und führender Nullen. Ungültige Eingaben zeigen HTTP 400 statt aller Sets.
Die Setdetail-Rückkehr erhält auch Mehrbox-Auswahlen. Fehlteile sind nach Thema,
Kategorie, Farbe und Box aufklappbar gruppiert und auf 25/50/100 Positionen pro
Seite begrenzt. Die alte Inline-Tabellenlogik wurde durch serverseitige Projektion
und den bestehenden typisierten Mengen-Batchweg ersetzt. Speichern, Fehler,
Wiederholung und Schutz offener Änderungen wurden im Browser geprüft.

**Verifikation:** Vier neue Mehrbox-Fälle zunächst rot nachgewiesen; alle
22 neuen gemeinsamen Filterfälle und die vorhandenen 38 Boxfilterfälle grün.
Vollständiger isolierter Windows-Lauf: **838 bestanden, 1 ausdrücklich
übersprungener Symlink-Rechtetest**, 78,48 % Coverage. Alle **30 JavaScript-Tests**
bestanden; BasedPyright meldet 0 Fehler/Warnungen. **58 Desktop-/Mobilansichten**
mit deutscher Oberfläche, Formularen, Token-/Import-Simulation und DataTables
bestanden. Zusätzlicher echter Browserlauf prüft gemeinsame Filter, Rückkehr,
Gruppen, getrennte Minifigurenmengen, Fehler/Wiederholung, Enter und Zurücksetzen.
Desktop- und Mobilansichten der Fehlteile wurden visuell nachgeprüft. Keine
Produktivdatenbankoperation, Migration oder produktiver App-Neustart. Benutzer-,
Sprach-, Architektur- und Testdokumentation sind im selben Paket aktualisiert.
Setdetail mit Rückkehr-/Tastatur-/Speicherfehlerfällen, alle drei PDF-Formate,
Lagerseiten und Lageretiketten bestanden ihre separaten Browserabläufe.
Ruff/Format und 99 lokale Verweise/Anker in acht Markdown-Dateien geprüft.

**Integration:** [PR #28](https://github.com/Kornhaas/Brick_Manager/pull/28) ist
auf `main` übernommen, Commit `5f519cf15a0ade092c4f950061d9ce2c9f8b00ab`.
Die heruntergeladene Linux-CI-Ausgabe weist **839 bestanden, 0 übersprungen,
78,51 % Coverage** aus. Auch der Hauptarbeitsbereich steht jetzt auf `main`;
integrierte UI-Quelldateien sind dort unverändert gegenüber dem Commit.
Die übrigen Community-/Bibliotheksdateien wurden vorab gesichert und ihre
Erhaltung einschließlich der vorhandenen Logbuchhistorie überprüft.

**Docker-Abschluss:** Der [main-Build 46262853757](https://github.com/Kornhaas/Brick_Manager/actions/runs/46262853757)
für denselben Commit ist vollständig erfolgreich: Linux-Tests, Build und Push
für amd64/arm64, Container-Gesundheitsprüfung mit Datenbankverbindung,
Sicherheitsscan und Deployment-Benachrichtigung. Die Anwendung wurde dafür
nicht gegen die Produktionssammlung gestartet. Kein weiterer UI-Quellcode
liegt nur lokal; offen bleiben die getrennten Community-/Bibliotheksarbeiten.


## 2026-11-29 – Boxnummernfilter der Fehlteile

**Ergebnis und Grund:** Nur leere Eingaben bedeuten noch „alle Sets“. Ungültige
oder absteigende Angaben liefern HTTP 400 mit Korrekturhinweis. Kopierte Striche,
führende Nullen, Listen und inklusive Bereiche wie `390-401` werden einheitlich
normalisiert; höchstens 10.000 Nummern verhindern unbegrenztes Aufweiten.
Kategorien, Liste und Minifigurenteile verwenden dieselbe exakte Auswahl. Das
AJAX-Nachladen der Kategorien verarbeitet wieder das tatsächliche Antwortobjekt.
Menü, Seitentitel und Überschrift werden auf gleiche Benennung geprüft; im
separaten main-Fix lautet diese entsprechend der dortigen Sprache „Missing Parts“.
Die bereits vorbereitete deutsche Gesamtoberfläche bleibt separat erhalten.

**Verifikation:** 6 echte Filter-Regressionen zunächst rot nachgewiesen, danach
38 neue Fälle grün. Im isolierten main-Arbeitsbaum bestanden 72 Python-Tests
einschließlich benachbarter Routen-/UI-Verträge. Echte Edge-Browserabläufe bei
1440/390 Pixeln bestanden: GET-Knopf/Enter, Kategorien/Liste, Minifigurenteile,
Ersatzteilumschaltung, leere/ungültige Auswahl, Korrektur und Zurücksetzen.
Externe Browserressourcen waren blockiert; kein visueller Audit. Keine
Produktivdatenbank geöffnet oder verändert, keine Migration. Benutzeranleitung,
Softwaredesign und Testanleitung beschreiben den Vertrag. GitHub-/Build-Ergebnis
wurde nach der Integration gesondert überprüft.

**Integration:** [PR #27](https://github.com/Kornhaas/Brick_Manager/pull/27)
nach grünen verpflichtenden Checks auf `main` übernommen,
Commit `6df3d123497acf565d6a2479d07edf7c44aa0925`. Der heruntergeladene
Linux-CI-Nachweis enthält **783 bestanden, 0 übersprungen, 78,17 % Coverage**.
Der gesamte Windows-Pre-Push-Lauf bestand mit 782 Tests und einem ausdrücklich
ausgewiesenen Skip ausschließlich für fehlendes Symlink-Recht (WinError 1314).
Unter Linux wurde dieser Test vollständig ausgeführt. Ruff/Format, sämtliche
Commit-Hooks, BasedPyright (0 Fehler) und 80 lokale Markdown-Verweise
einschließlich Ankern geprüft. Das verbleibende Sprach-/Community-Paket und
die Quellenbibliotheksänderungen im Hauptarbeitsverzeichnis bleiben erhalten.

**Docker-Nachweis:** Der [main-Lauf 46251958538](https://github.com/Kornhaas/Brick_Manager/actions/runs/46251958538)
ist vollständig erfolgreich: Tests, Build/Push für amd64/arm64 einschließlich
Containerprüfung, Sicherheitsscan und Deployment-Benachrichtigung. Die Registry-
Tags `main` und `latest` zeigen denselben Index-Digest
`sha256:e7f758622a25a1466cabb0d1ee8f52d87c9b0fd38f9c775c0358ddb84c2bd7e5`.
Ein zusätzlicher lokaler Abruf der Image-Konfigurationsblobs wurde von der
Registry-Verbindung zurückgesetzt; der Build-Nachweis stammt aus GitHub Actions.
Kein produktiver App-Prozess wurde durch lokale Verifikation neu gestartet.

## 2026-11-22 – Zentrale Quellenablage für Anleitungen und Modelle

**Ergebnis und Grund:** Auf ausdrücklichen Nutzerwunsch `data/instructions/` als gemeinsame
maßgebliche Quellenablage für Brick Manager und Brick Creation Creator ergänzt. PDFs zu 31012
bleiben an ihren bisherigen Pfaden. Modelle zu 31012, 5891 und 4956 liegen nach Set und Variante
unter `models/`; sechs weitere PDF-Bücher liegen direkt bei den jeweiligen Sets. Vier frühere
Referenzmodelle und ein Rückmeldungsbild wurden ebenfalls zentral hinterlegt. Quellenmanifest,
Musterkatalog und 21 Analysen dokumentieren Identität, Hash und Prüfgrenzen. Siehe
[Ablageanleitung](guides/reference-library.md) und [Konfiguration](reference/configuration.md).

**Prüfung:** Alle 22 erfassten Quellziele per SHA-256 gegen die Originale geprüft. Erster Lauf:
18 Kopien, vier identische bestehende PDFs; zweiter Lauf: null Kopien, 22 bereits vorhandene
Ziele. Der Creator erzeugte mit den elf zentralen Modellquellen ein rechnerisch gültiges
Hausmodell mit passender Stückliste. Seine isolierten Dateitests prüfen Wiederholung,
Konfliktabbruch vor Mutation und Pfadgrenzen. Lokale Markdown-Verweise geprüft.

**Grenzen:** Keine Brick-Manager-Laufzeit-, Browser- oder Datenbanktests, keine App-Starts,
Migrationen, Datenbankzugriffe oder Bestandsänderungen. Keine Originaldatei gelöscht oder
verschoben. Datenbankschema und Laufzeitarchitektur sind unverändert; deshalb keine Änderung
der Schema-/Designdokumente. Die bestehende Webansicht listet weiterhin nur PDFs/Bilder, keine
Modelldateien. Studio-/physische Bauprüfung, OneDrive-Synchronisierung und Restore sind offen.

Das Logbuch dokumentiert abgeschlossene Arbeitsaufträge ab seiner Einführung. Frühere Berichte bleiben unter [Historie](history/README.md); historische Ergebnisse werden nicht nachträglich erfunden. Neuere Einträge stehen oben. Datum, Ergebnis, Grund, betroffene Dokumente, ausgeführte Prüfungen und offene Grenzen festhalten. Bei reinen Detailänderungen ohne Designauswirkung dies kurz begründen.

## 2026-11-22 – Deutsche Oberfläche und Community-Grundlagen

**Ergebnis:** Alle aktiven Arbeitsseiten verwenden deutsche Navigation,
Überschriften, Formulare, Statusbeschriftungen, Dialoge sowie Lade-, Leer-,
Speicher- und Fehlertexte. Auch nachgeladene Box-/Fehlteiltabellen,
Importfortschritt, Tokenmeldungen, DataTables, zugängliche Beschriftungen,
Web-App-Beschreibung und Projektbanner sind berücksichtigt. Originalverpackt,
Setpflege, Übersicht und Boxnummer sind einheitlich benannt. Die visuelle
Nachprüfung korrigierte außerdem den zu dunklen Titel im Preisquellenhinweis.

`ui_text_service.py` stellt Jinja und dem Browser dieselben Status- und
Rückmeldetexte bereit. `ui_text.js` lokalisiert bekannte API-Antworten, Parameter
und generierte Lagerort-Präfixe an der Darstellungsgrenze; unbekannte externe
Fehler erhalten einen deutschen Aufgabenhinweis. Katalog-/Themen-/Farbnamen,
Adresswerte, persistierte Statuscodes, Formularnamen und JSON-Verträge bleiben
erhalten. Keine Datenmigration. Die neuen Präsentationshelfer werden beim
nächsten regulären App-Start registriert; kein produktiver Prozess wurde gestartet
oder neu gestartet.

**Community:** Nach ausdrücklicher Auswahl des Nutzers MIT-Lizenz mit Poetry-
Metadaten ergänzt. Beitragsregeln, Verhaltenskodex und Barrierefreiheit liegen
zentral in `docs/`; `SECURITY.md` verweist auf die Sicherheitsreferenz und den
bereits aktivierten privaten Meldeweg. Drei deutsche Issue-Formulare, deren
Kontaktkonfiguration und eine PR-Vorlage liegen unter `.github/`. Der
Policy-Resolver bestätigt die neue Root-Richtlinie für die Routen. Es wurden
keine pauschalen Ausschlüsse oder neu akzeptierten Risiken festgelegt.
Die Repositorybeschreibung wurde tatsächlich auf Deutsch gesetzt und die
Dokumentations-Homepage von `master` auf `main` korrigiert.

**Verifikation:** 25 neue Sprachfälle zunächst rot, danach grün; mit Meldungs-,
Adress- und API-Vertragsfällen sind es 34 neue Python-Regressionen.
Vollständige isolierte Linux-Suite: **779 bestanden, 0 fehlgeschlagen,
0 übersprungen; 76,25 % Coverage** in 117,53 s. **30 JavaScript-Tests bestanden**.
58 Desktop-/Mobilansichten mit Sprach-/DataTables-Prüfung sowie simulierte
englische Tokenfehler/-erfolge und Importmeldungen im echten Browser bestanden.
Setdetail einschließlich Speichern/Retry, Filter-/Scrollrückkehr und Tab/Enter,
alle drei Set-PDF-Formate, Lageraufgaben und Lageretiketten separat bestanden.
Die alte Browserfixture deklariert UTF-8, damit deutsche Texte korrekt ankommen.
Keine echten Zugangsdaten, Konten oder Katalogimporte für die Prüfung verwendet.
Ruff/Format und BasedPyright bestanden. Issue-YAML, deutsches Manifest und
Poetry-Metadaten samt Lockdatei geprüft; Poetry meldet weiterhin die vorhandene
veraltete `[tool.poetry]`-Metadatenstruktur. 156 lokale Dokumentationsverweise
in 15 Markdown-Dateien einschließlich Ankern geprüft.

**Grenzen:** Der anfängliche Windows-Gesamtlauf hatte zusätzliche bekannte
Umgebungsfehler bei Symlink-Rechten und dem Linux-Interpreterpfad. Der grüne
Gesamtlauf ist ausdrücklich der Linux-Nachweis; die Browserprüfungen liefen mit
Windows/Edge. Kein vollständiger WCAG-Audit oder physischer iPad-/Drucktest.
Die Dateien liegen auf `codex/german-ui-community`; GitHub zeigt neue
Community-Dateien erst nach Übernahme auf den Standardbranch. Keine Behauptung
einer bereits vollständigen grünen Remote-Community-Checkliste.
Sprachreferenz, UI-Konzept, Softwaredesign, Benutzer-/Testanleitung,
Community-Dokumente, Qualitätsplan und Index sind im selben Paket gepflegt.

## 2026-11-22 – UI-Paket zur Integration auf main freigegeben

**Umfang:** Der Nutzer beauftragt die Veröffentlichung des einheitlichen
UI-Rahmens einschließlich aller aktiven Vorlagen, Fachstyles, Icons,
Regressionen und Dokumentation auf `main`. Vor der Integration zeigen
`main`, `origin/main` und die Basis von `codex/unified-ui-concept` auf denselben
Commit `954d796`; es gibt keine zwischenzeitlichen Remote-Änderungen und keine
fremden lokalen Änderungen im Integrationspaket.

**Nachweise und Ablauf:** Die geprüften 745 Python-Tests, 25 JavaScript-Tests,
58 Desktop-/Mobilansichten sowie die gesonderten Speicher-/Lager-/PDF-Abläufe
sind im folgenden Eintrag dokumentiert. Die Git-Hooks bleiben für Commit und
Push aktiv; der Pre-Push-Hook führt die vollständige isolierte Suite erneut
aus. Der zu diesem main-Commit gehörende Docker-Lauf wird bis zum Endergebnis
verfolgt, einschließlich Multiarch-Push, Healthcheck und Security-Scan. Der
Abschlussbericht nennt den tatsächlich veröffentlichten Commit und den
zugehörigen Workflow-Link; dieser Freigabeeintrag behauptet kein vorab
erfolgreiches Remote-Ergebnis. Keine weitere Design-/Bedienänderung nötig;
das [UI-Konzept](architecture/ui-design-system.md) bleibt die Referenz.
Kein Produktionsserver-Neustart oder Live-Datenbankzugriff Teil der Integration.

## 2026-11-22 – Einheitlicher UI-Rahmen für alle Arbeitsseiten

**Ergebnis und Grund:** Die bisherige Farbangleichung ließ unterschiedliche
Seitenaufbauten bestehen. Alle 20 aktiv gerenderten HTML-Seitenvorlagen erben
jetzt `base.html`: gemeinsame Navigation, Ressourcen, Sprunglink und Hauptbereich.
Zentrale Makros und Design-Tokens vereinheitlichen Seitenköpfe, Inhaltskanten,
Icons, Karten, Formulare, Tabellen, Nebenaktionen und Rückmeldungen. Dashboard
und Setdetail behalten fachliche Kopfvarianten. Verstreute Inline-CSS-Blöcke
sind als Fach-CSS ausgelagert, konkurrierende globale Regeln aus `styles.css`
entfernt. Boxpflege zeigt ihren Titel vor der Druckwarteschlange; Suche,
Verwaltung und leere/gefüllte Ergebnisse verwenden denselben Komponentenrahmen.

**Mitbehobene Zustände:** Ein leerer Lagerortdialog bindet keinen fehlenden
Speichern-Knopf mehr. Scanergebnisse besitzen korrekt geschlossenes Editor-Markup,
beschriftete Lagerfelder und eindeutige Tabellennamen pro Teil. Leere Scanlisten
zeigen eine hilfreiche Rückmeldung. Tabellen scrollen lokal; Knopftexte bleiben
auch als Links und beim Hover lesbar. Der mobile Setdetail-Überlauf ohne externe
Bootstrap-Ressourcen wurde im bestehenden Browserlauf gefunden und durch
eigenständiges Border-Box-Sizing im gemeinsamen Rahmen behoben.

**Verifikation:** 26 anfänglich rote Rahmenfälle wurden grün; mit dem
Mehrfach-Scanfall sind es 27 neue Regressionen. Vollständige isolierte Linux-Suite:
**745 bestanden, 0 fehlgeschlagen, 0 übersprungen; 76,16 % Coverage** in 144,22 s.
Nach den letzten Leerzustands-/Markup-Anpassungen zusätzlich alle 54 Rahmen-
und bisherigen UI-Verträge bestanden. Alle 25 JavaScript-Tests bestanden.
Der neue Browserlauf prüft 58 Desktop-/Mobilansichten mit echten Vendor-Styles,
synthetischen Daten, Formularübermittlung, Navigation, Fokus und Druckansicht.
Screenshots wurden stichprobenartig visuell geprüft. Bestehende Setdetail-
(einschließlich Tab, Save/Retry und Listenrückkehr), drei Set-PDF-Formate,
Lagerseiten- und Lageretiketten-Browserläufe bestanden. Ruff/Format,
JavaScript-Syntax und Whitespace-Prüfung bestanden; lokale Dokumentationslinks
wurden einschließlich ihrer Zielanker geprüft.

**Dokumentation und Grenzen:** [UI-Konzept](architecture/ui-design-system.md),
Architekturübersichten, Design, Entscheidung, Benutzer- und Testanleitung
beschreiben Komponenten und Erweiterungsregeln; der Index führt das Konzept.
Keine Nutzungsstudie, kein vollständiger WCAG-Audit, kein physisches iPad und
kein physischer Drucktest. Sprachmischung und nicht geroutete historische
Vorlagen sind explizit abgegrenzt. Das UI-Paket liegt auf
`codex/unified-ui-concept`; kein Produktionsstart, Datenbankeingriff oder
Produktionsdeployment für die Prüfung.

**Vorheriger Integrationsauftrag abgeschlossen:** Farbkorrektur und Tab-Navigation
sind als `954d79683016e6fb71047bd23d5b36e863d3bd11` auf `main` veröffentlicht.
Der zugehörige [Docker-Lauf](https://github.com/Kornhaas/Brick_Manager/actions/runs/45056728562)
ist vollständig erfolgreich: Tests, Multiarch-Build/Push, Container-Healthcheck,
Security-Scan und abschließender Deploy-Mitteilungsjob. Das ist ein Image-Release,
kein Update des externen Produktionsservers.

## 2026-11-22 – Farb- und Tab-Korrekturen für main freigegeben

**Umfang:** Die beiden zuvor lokal geprüften Korrekturen werden gemeinsam mit
ihren Regressionen und den betroffenen Anleitungen auf `main` versioniert:
sichere Farbmuster aus dem älteren Lesemodell sowie direkte Tab-/Umschalt+Tab-
Navigation zwischen bearbeitbaren Mengenfeldern. Der Abgleich mit `origin/main`
ergab vor der Integration denselben Ausgangsstand `2fa6579`, ohne Konflikte oder
weitere lokale Änderungen außerhalb dieses Pakets.

**Verifikation vor Veröffentlichung:** Vollständige isolierte Linux-Suite:
**718 bestanden, 0 fehlgeschlagen, 0 übersprungen; 75,47 % Coverage** in 88,73 s.
Ruff/Formatprüfung beider betroffenen Testdateien, JavaScript-Syntaxprüfung
und Whitespace-Prüfung bestanden. Die vorherigen Einträge beschreiben die
bereits ausgeführten Regressionen und Desktop-/Mobil-Browsernachweise.
Design, Bedienung und Testanleitung werden mit demselben Commit gepflegt.

**Veröffentlichungsgrenze:** Git-Hooks bleiben aktiv. Der Remote-Nachweis bezieht
sich auf den tatsächlich veröffentlichten main-Commit und den vollständig
abgeschlossenen [Docker-Workflow](../.github/workflows/docker-image.yml),
einschließlich Healthcheck und Trivy; siehe [Betriebsanleitung](guides/docker.md#build-und-veröffentlichung-auf-github).
Der dortige Deploy-Job ist weiterhin eine Mitteilung, kein Produktionsupdate.
Keine Live-Datenbankmigration oder Serverneustart Teil dieser Integration.

## 2026-11-22 – Direkte Tab-Navigation in der Setdetailseite

**Ergebnis:** Tab und Umschalt+Tab wechseln aus einem Mengenfeld direkt zum
nächsten bzw. vorherigen sichtbaren, bearbeitbaren Mengenfeld. Bildvorschauen,
eingeklappte Farbgruppen und versteckte, deaktivierte oder schreibgeschützte
Felder werden übersprungen. Tab speichert nicht; Enter behält seinen
Speicherablauf. An den Rändern bleibt die normale Tastaturnavigation erhalten,
einschließlich erreichbarer Bildvergrößerung. Tab-Tastaturvarianten werden
erkannt, Browser-Shortcuts und IME-Eingaben nicht abgefangen. Die Scriptversion
in der Vorlage wurde aktualisiert, damit Browser die Änderung laden.

**Verifikation:** Das Browserfixture besitzt jetzt wirkliche Bild-Schaltflächen.
Vor der Korrektur scheiterte der neue Test am Fokus auf einem Bild statt dem
nächsten Mengenfeld. Ein weiterer Fehler bei geschlossenen `details` wurde
durch deren ausdrücklichen Ausschluss korrigiert; Clientrechtecke allein
genügten im getesteten Browser nicht. Danach bestand der isolierte Edge-Lauf
bei 1365 und 390 Pixeln: vor/zurück, verborgene/geschlossene/deaktivierte/
schreibgeschützte Ziele, geänderter Entwurf ohne POST, Tastaturvarianten,
Shortcuts, erreichbare Bildvorschau und reguläres Verlassen der Mengenfolge.
Auch bestehende Save-/Retry-/Minifiguren-/Listenrückkehrfälle bestanden.
74 fokussierte Pythonprüfungen bestanden, 0 fehlgeschlagen/übersprungen.
Ruff/Formatprüfung des Browserlaufs und `node --check` des Controllers bestanden.

**Dokumentation und Grenzen:**
[Benutzeranleitung](guides/user-guide.md#mengen-speichern-und-setlisten-verwenden),
[Softwaredesign](architecture/software-design.md) und
[Testanleitung](guides/testing.md#farbgruppen-und-visuelle-identität) aktualisiert.
Keine physische iPad-/Safari-Prüfung und kein neuer vollständiger Suite-Lauf.
Die vorhandene Farbmusterkorrektur bleibt erhalten. Änderungen liegen lokal vor;
kein Serverneustart, Datenbankschreibzugriff oder Remote-Build.

## 2026-11-22 – Farbmuster bei aktualisierten Templates korrigiert

**Ergebnis und Ursache:** Das schraffierte Ersatzmuster aus dem Screenshot ließ
sich mit der aktuellen Vorlage und dem älteren Lesemodell ohne `color_hex`
reproduzieren. Die vorhandenen Katalogwerte für Schwarz, Bright Green und Dark
Bluish Gray wurden über eine ausschließlich lesende SQLite-Verbindung geprüft
und sind gültig. Ein neuer Template-Stand bei einem weiterhin alten Python-
Lesemodell ist daher eine passende Erklärung; der laufende Serverprozess wurde
nicht verändert oder inspiziert.

Das Farbmuster-Makro verwendet bei vollständig fehlendem `color_hex` jetzt das
bereits vorhandene `color_rgb`, nach eigener Prüfung auf exakt sechs
Hexzeichen. Gruppenüberschriften und Teilezeilen zeigen damit bekannte Farben
auch über diese Versionsgrenze. Explizit ungültige normalisierte Farben und
unzulässige Rohwerte bleiben beim Ersatzmuster. Kein Daten-/API-Vertragswechsel.

**Verifikation:** Vier gültige RGB-Fälle scheiterten vor der Korrektur an
fehlenden Farbstilen. Acht neue Fälle decken Schwarz, Grün, Grau,
Kleinbuchstaben und ungültige Werte einschließlich sechs Nicht-Hexzeichen ab.
Mit den bestehenden Detail-/UI-Prüfungen: **74 bestanden, 0 fehlgeschlagen,
0 übersprungen**. Ruff und Formatprüfung bestanden. Der isolierte Edge-Smoke
wurde zusätzlich mit dem älteren Lesemodell ausgeführt: 12 Seiten-/Viewportfälle,
berechnete Farbfeldfarbe, Gruppen-/Mengenanzeige, Einklappen, Suche,
Fehlervalidierung und Speichern/Neuladen bestanden ohne Skriptfehler.

**Dokumentation und Grenzen:** Darstellungsvertrag im
[Softwaredesign](architecture/software-design.md#farbgruppen-und-gemeinsames-erscheinungsbild)
und Regression in der [Testanleitung](guides/testing.md#farbgruppen-und-visuelle-identität)
ergänzt. Die Benutzeranleitung bleibt gültig, da sich die Bedienung nicht ändert.
Kein Produktionsneustart, keine Datenbankänderung und kein neuer Remote-Build.
Die Korrektur liegt im Arbeitsbaum vor; eine Seitenaktualisierung lädt die
geänderte Vorlage gemäß `TEMPLATES_AUTO_RELOAD`.

## 2026-11-22 – Gemeinsames Erscheinungsbild und Farbgruppen in der Setpflege

**Ergebnis:** Das Dashboard liefert die gestalterische Grundlage für ein
gemeinsames Indigo-/Türkis-/Violett-System. Lokale SVG-Symbole, ein neues
Bricks-Signet (SVG/PNG/ICO), Illustrationen, Arbeitsbereichsköpfe und ein
README-Banner ersetzen den bisherigen uneinheitlichen Auftritt. Die Navigation
kennzeichnet aktive Bereiche; Formulare, Karten, Fokus und reduzierte Bewegung
nutzen gemeinsame Regeln. Die vorhandenen Seiten-/Servicegrenzen bleiben erhalten.

**Setpflege:** Reguläre, Ersatz- und Minifigurenteile besitzen aufklappbare
Untergruppen nach Farbe mit Farbmuster und Positionszähler. Gleiche Soll-/Istmenge
wird grün, Abweichung rot mit Text dargestellt; ungültige Eingaben bleiben klar
gekennzeichnet. Zähler und Zeilen folgen dem Entwurf, die Speicherbestätigung
bleibt separat. Suche öffnet Treffer, leere Gruppen verschwinden, Validierung
öffnet alle Vorfahren des fehlerhaften Feldes. Speichern erhält geschlossene
Gruppen. RGB wird vor CSS-Ausgabe auf sechs Hexstellen begrenzt; Transparenz ist
zusätzlich lesbar. Kein Datenmodell- oder bestehender JSON-Lesevertragswechsel.

**Verifikation:** Acht neue Pythonfälle, zunächst fehlende Gruppierung/Zustände/
Farbmuster nachgewiesen; ein anfänglich unzulässiger NULL-Testwert wurde anhand
des Modells korrigiert. 66 fokussierte Prüfungen bestanden. Vollständige
Linux-Suite: **710 bestanden, 0 fehlgeschlagen, 0 übersprungen; 75,47 % Coverage**.
Ruff und BasedPyright für betroffene Pythondateien bestanden; 25 Node-Prüfungen
bestanden auf Windows (Node liegt nicht im Devcontainer-PATH). Der isolierte
Edge-Smoke prüfte sechs Seiten bei 1440/390 Pixeln, mobile Menüs, Fokus, Assets
und den vollständigen Farbgruppen-/Mengen-/Validierungsablauf. Die bisherigen
Setdetail- und PDF-Browserläufe bestanden einschließlich Filter-/Scrollrückkehr,
503-Retry, Enter/Tab, Minifiguren und drei PDF-Formaten. Desktop-/Mobil-PNGs wurden
visuell geprüft; SVG/XML, PNG/ICO-Größen und lokale Markdown-Dateilinks geprüft.

**Dokumentation und Grenzen:**
[Softwaredesign](architecture/software-design.md#farbgruppen-und-gemeinsames-erscheinungsbild),
[Bedienung](guides/user-guide.md#mengen-speichern-und-setlisten-verwenden) und
[Prüfablauf](guides/testing.md#farbgruppen-und-visuelle-identität) aktualisiert.
Die [GitHub-Empfehlung](plans/github-quality-and-identity.md) trennt überprüfte
Einstellungen von Vorschlägen; keine Repository-Schutzregeln oder Kontobilder
umgestellt. Neue Social-Preview-PNG liegt bereit, das vorhandene GitHub-Bild wurde
nicht ersetzt. Keine vollständige WCAG-Abnahme oder Nutzerstudie; vorhandene
CDN-Abhängigkeiten bleiben. Keine Produktivdaten/-server verändert.

## 2026-11-22 – Docker-Paketbefunde korrigiert und PR #26 geprüft

**Ergebnis:** Alle 32 gemeldeten Code-Scanning-Befunde stammen aus Trivy und
betreffen vier Alpine-Pakete im veröffentlichten Image: krb5-libs (21),
libcrypto3 (5), libssl3 (5), zlib (1). Beide Docker-Stufen aktualisieren geerbte
Pakete; CI zieht das Basisimage neu und baut die Runtime-Stufe ohne Layer-Cache.
Trivy lässt bei allen Schweregraden den Workflow fehlschlagen, SARIF wird auch
dann hochgeladen. Der Scan bleibt nach der Veröffentlichung angeordnet.

**Verifikation:** Ein frisch gebauter, isolierter Kandidat enthält
krb5-libs 1.22.3-r0, libcrypto3/libssl3 3.5.9-r1 und zlib 1.4-r0.
Mit Trivy 0.76.2: Ausgangsimage 32 tatsächliche Befunde, Kandidat 0, Exitcode 0.
Beide Originalberichte sind im Security-Artefaktspeicher erhalten. Zwei neue
Konfigurationsregressionen scheiterten zunächst und bestanden nach Korrektur
zusammen mit dem vorhandenen Release-Test. Keine Alerts manuell geschlossen
oder ausgeblendet. Nach dem Push bestätigt die GitHub-API alle ursprünglichen
Alerts 7311–7342 als `fixed`, insgesamt 0 offene Code-Scanning- und
0 offene Dependabot-Meldungen. Der Ergebnisabgleich wurde im Security-Speicher
aufbewahrt. Die Suite mit dem Dependency-Update bestand zuvor 702 Tests.

**PR #26:** Pylint 4.0.9/Astroid 4.0.4 wurden als reine Entwicklungsabhängigkeiten
lokal zusammengeführt. Pylint startet mit gültiger Konfiguration ohne Fehler
oder fatale Meldungen; bestehende Konventions-/Warnhinweise bleiben sichtbar.
`poetry check --lock` und `make audit` bestanden; der Audit überspringt das
nicht veröffentlichte eigene Paket. Paket-/Test- und Docker-Verträge sind in
[Qualitätswerkzeugen](reference/quality-tooling.md),
[Tests](guides/testing.md#container-sicherheitsregressionen) und
[Docker-Betrieb](guides/docker.md#sicherheitsupdates-des-images) beschrieben.
Keine Produktivoperation. PR #26 wurde von GitHub als gemergt bestätigt
(`f46261f`). Sicherheitskorrektur und schnittoptimierte Etiketten sind mit
`c45b445` auf main. Der vollständige
[Docker-Lauf 45047805744](https://github.com/Kornhaas/Brick_Manager/actions/runs/45047805744)
bestand Tests, Multiarch-Build/Push, Healthcheck, Trivy/SARIF und
Bereitstellungsmitteilung. Die UI-Erweiterung oben folgt in einem eigenen Commit.

## 2026-11-22 – Seitenetiketten für den Papierschneider angeordnet

**Ergebnis:** MB-4 und Big Box verwenden keine 5-mm-Stege mehr zwischen den
Seitenetiketten. Alle Streifen beginnen an derselben linken Schnittkante bei
10 mm und teilen ihre horizontalen Kanten. Die Reihen können direkt getrennt
und gleich breite Paare anschließend rechts gemeinsam gekürzt werden; eine
kurze Schnittfolge steht im PDF-Fußbereich. MB-4 spart drei Zwischenstreifen,
Big Box einen je Seitenbogen. Maße, Seitenzahlen, Deckel und MB-1-Kreuz bleiben
erhalten. Es gibt keine Änderung am HTTP-/Druckstatusvertrag oder Datenmodell.

**Verifikation:** Zwei neue PDF-Regressionsfälle scheiterten am Ausgangsstand
(kürzere MB-4-Streifen links bei 41 statt 10 mm; 5 mm Abstand zwischen den
Big-Box-Reihen) und bestanden nach der Korrektur. 58 fokussierte Prüfungen auf
Windows bestanden; vollständige Linux-Suite: 700 bestanden, 0 fehlgeschlagen,
0 übersprungen, 75,45 % Gesamt-Coverage. Der isolierte Edge-Lauf bestätigte alle
drei PDF-Downloads, Seitenzahlen, Bildwarnung, Retry, Filter und Druckstatus.
Die drei veränderten Seiten mit Setbild 71486-1 wurden mit Poppler gerendert
und visuell geprüft. Ruff, Formatprüfung und BasedPyright für den Dienst bestanden;
lokale Dokumentationslinks und Whitespace mit CRLF-Berücksichtigung geprüft.

**Dokumentation und Grenzen:** Schnittfolge in der
[Benutzeranleitung](guides/user-guide.md#setetiketten-herunterladen), Layoutvertrag
im [Softwaredesign](architecture/software-design.md#pdf-setetiketten) und
Nachweise in der [Testanleitung](guides/testing.md#pdf-setetiketten) aktualisiert.
Kein tatsächlicher Papierschneider-/Drucktest und keine Produktivoperation.
Die Änderung liegt lokal vor; noch kein Commit, Push oder neuer Docker-Build.

## 2026-11-22 – Setpflege auf main integriert und Docker-Veröffentlichung geprüft

**Integration:** Die 31 offenen Dateien mit eigener Setdetailseite,
kontexterhaltender Liste, Minifigurenkorrekturen und PDF-Etiketten einschließlich
Dokumentation und Lockfile wurden als
[`9ab2b70`](https://github.com/Kornhaas/Brick_Manager/commit/9ab2b702e3c1078e9dd083609db182af6934f0e5)
direkt auf dem bereits aktuellen `main` zusammengeführt und gepusht. GitHub
nahm den direkten Push mit der konfigurierten Adminausnahme an; die erwarteten
Statusprüfungen wurden anschließend erfolgreich abgeschlossen. Kein Force-Push
und keine Deaktivierung von Git-Hooks.

**Verifikation:** Commit-Hooks erfolgreich; der Linux-Push-Hook bestätigte
698 bestandene Tests, 0 fehlgeschlagen/übersprungen und 75,45 % Coverage.
Der vollständige
[Docker-Workflow 45037619613](https://github.com/Kornhaas/Brick_Manager/actions/runs/45037619613)
für diesen Commit endete erfolgreich: 698 CI-Tests (75,46 % Coverage),
Multiarch-Build/Push, Container-Healthcheck mit `database=connected` und
`status=healthy`, Trivy/SARIF und Bereitstellungsmitteilung. Auch die separaten
Python-, Pylint- und Codacy-Läufe bestanden. Die veröffentlichten Plattformen
`linux/amd64` und `linux/arm64` wurden per Registry-Manifest und Revision-Label
gegen den Commit geprüft. `main` und `latest` zeigten auf
`sha256:68ab800c1a48bf9c4d2924d760029aec81e3296d40b1daada92bf02b37e9445d`.

**Umgebungsreparatur:** Der erste Push wurde irrtümlich aus Windows gestartet.
Sein Hook versuchte die gemeinsame Linux-`.venv` neu anzulegen und scheiterte.
Die Linux-Umgebung wurde aus dem Lockfile einschließlich Projektinstallation
wiederhergestellt; der anschließende Hook lief vollständig im Devcontainer.
Durch gemischte Git-Zeilenenden entstandene scheinbare Arbeitsänderungen wurden
erst byteweise auf ausschließlich CRLF-/LF-Unterschiede geprüft und dann an den
Index angeglichen; keine fachlichen Änderungen verworfen.

**Dokumentation und Grenzen:**
[Entwicklungsanleitung](guides/development.md#gemeinsamer-windows-linux-workspace-und-git-hooks)
und [Docker-Betrieb](guides/docker.md#build-und-veröffentlichung-auf-github)
dokumentieren den richtigen Hook-Kontext und die vollständige Build-Abnahme.
Lokale Markdown-Links und Whitespace mit CRLF-Berücksichtigung geprüft.
Die Abschlussdokumentation verändert keinen Anwendungscode. Der CI-Job „Deploy“
ist ausschließlich eine Mitteilung; kein Produktionsserver wurde aktualisiert
oder neu gestartet. Der Workflow enthält weiterhin nicht blockierende Hinweise
auf ältere Node-20-Actiondeklarationen, die GitHub auf Node 24 ausführt. ARM64
wurde gebaut und veröffentlicht, aber nicht separat auf ARM64-Hardware gestartet.

## 2026-11-22 – PDF-Schachteletiketten für MB-1, MB-4 und Big Box umgesetzt

**Ergebnis:** Die Setliste lädt native ReportLab-PDFs für alle drei Formate.
Die vom Nutzer genannten Schachtelmaße 160 × 110 × 50, 320 × 225 × 50 und
305 × 229 × 102 mm bestimmen die Etiketten mit mindestens 5 mm Kantenabstand
und maximal 277 × 190 mm auf A4 quer. MB-1 benötigt eine Kreuzseite, MB-4 zwei
Seiten, Big Box drei. Lange und kurze Seiten erhalten unterschiedliche Breiten;
das höhere neue Format erhält 92 mm hohe Seitenetiketten. Schnittlinien,
eingebettete Schriften/Bilder und ein 100-%-Druckhinweis unterstützen den Ausdruck.
Lange Namen werden eingepasst; fehlende Bilder durch Platzhalter und Warnung erklärt.
Filter, sichtbare Fehler mit Retry und der bestehende automatische Druckstatus
nach erfolgreicher Dateierzeugung bleiben erhalten.

**Bereinigung und Architektur:** Auf ausdrücklichen Auftrag sind beide
DrawIO-Vorlagen und die XML-/Platzhalter-Ersetzung vollständig entfernt.
Der bisherige Endpunkt liefert jetzt ausschließlich `application/pdf`; Route,
Browser und Artefakttests verwenden den neuen Vertrag. Es gibt keinen
Konvertierungsprozess oder Kompatibilitätsexport. Der Setetikettendienst bleibt
HTTP-/ORM-unabhängig; Bilder werden über HTTPS zu begrenzten Kataloghosts ohne
Weiterleitungen geladen, mit Zeit-/Byte-/Pixellimits validiert und optional per
URL-Hash gecacht. PDFs werden atomar geschrieben; Schreib-/Commitfehler erhalten
den bisherigen Druckstatus durch Rollback. `pypdf` wurde nur für Entwicklungstests
gelockt; vorhandene fremde Lockfile-Aktualisierungen blieben erhalten. Generierte
Beispiel-PDFs und Renderdateien sind von Git ausgeschlossen.

**Verifikation:** Zwei PDF-Vertragstests scheiterten vor der Umstellung an
`application/xml` statt PDF und bestanden anschließend. Aktuell 56 gezielte
PDF-/HTTP-/Bild-/Dateiregressionen bestanden auf Windows und Linux. Vollständige
Linux-Suite: 698 bestanden, 0 fehlgeschlagen, 0 übersprungen, 75,45 % Coverage;
Setetikettendienst 99 % einschließlich Branches. Alle 25 Node-Tests bestanden.
Edge prüfte drei echte PDF-Downloads, Seitenzahlen 1/2/3, Bildwarnung, Fehler/Retry,
Filter und Druckstatus; die vier vorhandenen Detail-/Minifigurenabläufe bestanden
erneut. Die sechs Beispielseiten für Box 187 mit echtem Katalogbild sowie ein
Platzhalter-/Langtitelbeispiel wurden mit Poppler gerendert und visuell geprüft.
Ruff, Formatprüfung, JavaScript-Syntax und BasedPyright für die Backenddateien
bestanden. Dokumentationslinks und `git diff --check` mit CRLF-Berücksichtigung
geprüft; keine Vorlagendatei oder DrawIO-Erzeugungslogik im Laufzeitpfad verblieben.

**Dokumentation und Grenzen:** Bedienung und Maße in der
[Benutzeranleitung](guides/user-guide.md#setetiketten-herunterladen), Vertrag und
Bildgrenzen im [Softwaredesign](architecture/software-design.md#pdf-setetiketten),
außerdem Architektur, Entscheidung, Konfiguration, Testanleitung und
[Umsetzungsplan](plans/architecture-usability-improvements.md#vorschlag-schachteletiketten-direkt-als-pdf-22-november-2026)
aktualisiert. Schachtelmaße stammen aus den Nutzerangaben, nicht aus einer
physischen Messung; ein realer Probeausdruck bei 100 % steht aus. Ein PDF-Download
bestätigt keinen physischen Druck. Tests verwendeten ausschließlich isolierte
Datenbanken und temporäre Ausgaben; Beispiele wurden ohne Datenbank erzeugt.
Keine Produktionsdaten verändert, kein App-Neustart und kein Deployment.

## 2026-11-22 – Direkte PDF-Ausgabe für Schachteletiketten empfohlen

**Analyseergebnis:** Die bereitgestellte MB-4-DrawIO-Datei und die vorhandene
Etikettenerzeugung wurden lesend verglichen. Automatischer DrawIO-PDF-Export ist
per offizieller CLI möglich; für dieses Projekt wird direkte PDF-Erzeugung mit
dem bereits eingesetzten ReportLab empfohlen. Das erfordert einmaliges
Nachbilden der beiden Schachtellayouts, vermeidet danach einen zusätzlichen
Exportprozess und erlaubt explizite Druckmaße und gezielte Artefakttests.
Ein großes Deckelmotiv und vier Seitenstreifen wurden in der MB-4-XML erkannt;
reale Maße und Seitenaufteilung müssen bei Umsetzung abgeglichen werden.

**Dokumentation und Nachweise:** Abwägung, vorgeschlagener Bedienablauf,
Komponentengrenzen, additive Einführung und Prüfplan im
[Vorschlag für PDF-Schachteletiketten](plans/architecture-usability-improvements.md#vorschlag-schachteletiketten-direkt-als-pdf-22-november-2026)
festgehalten. Geprüft wurden XML, `pyproject.toml`, vorhandene ReportLab-Ausgabe,
Setetikettenroute/-dienst und die offiziellen DrawIO-/ReportLab-Dokumentationen.
Lokale Dokumentationslinks und Whitespace geprüft. Keine neuen Laufzeittests:
keine Implementierung geändert. Kein PDF erzeugt, kein visueller/physischer
Drucknachweis und kein DrawIO-Headless-Export getestet. Keine Produktionsoperation.
Vorschlag noch nicht angenommen; aktuelle Bedien-/Architekturverträge bleiben
unverändert, deshalb keine Aktualisierung ihrer Ist-Beschreibungen.

## 2026-11-22 – Erneute Etikettenfehlermeldung auf alten Laufzeitstand eingegrenzt

**Nachprüfung:** Im zugänglichen Container begann der laufende Flask-Prozess um
12:40 UTC; Route und Template der Etikettenkorrektur wurden erst um 13:03 UTC
geändert. Der Prozess verwendet daher noch den vorher importierten Python-Code.
Die gemeldete Skriptadresse `set-detail-1` gehört ebenfalls zum älteren Stand;
das aktuelle Template verwendet `set-label-2`. HTTP 304 bedeutet Browsercache,
nicht erfolgreiche Übernahme einer Backendänderung. Alle 22 isolierten
Etikettenregressionen bestanden erneut unter Linux (0 fehlgeschlagen/übersprungen).

**Betriebsgrenze:** Kein Neustart, keine Produktionsschreibprüfung und kein
Deployment vorgenommen. Der erforderliche Neustart mit der aktuellen
Produktivkonfiguration benötigt gemäß AGENTS.md einen separaten ausdrücklichen
Produktionsauftrag, weil der Start Migrationen und Jobs auslösen kann; siehe
[Produktivdatenbank](reference/configuration.md#produktivdatenbank). Keine weitere
Design-/Referenzänderung erforderlich: Diagnose des Laufzeitstands, keine neue
Implementierungsänderung. Die bereits dokumentierte und getestete Korrektur
bleibt unverändert; ihre Aktivierung im laufenden Prozess steht aus.

## 2026-11-22 – HTTP-400-Fehler bei Setetiketten behoben und abgesichert

**Ursache und Ergebnis:** Der gemeldete MB-4-Download für Box 187 suchte die
DrawIO-Vorlage relativ zum Prozessarbeitsverzeichnis statt wie Flask relativ
zum Anwendungsverzeichnis. Zwei neue Regressionen reproduzierten HTTP 400 vor
dem Fix für MB-1 und MB-4. Der neue `set_label_service.py` löst Vorlagen korrekt
auf, erzeugt gültiges XML auch bei Katalogsonderzeichen und schreibt atomar.
Die Route validiert Anfragen und rollt bei Erzeugungs-/Commitfehlern zurück.
Der bestehende automatische Druckstatus nach erfolgreicher Erzeugung bleibt
erhalten; fehlgeschlagene Ersetzungen beschädigen keine vorherige Datei.
Der Browser meldet Fortschritt, Erfolg und Fehler an der Box, erlaubt Retry
ohne Filterverlust und aktualisiert den Druckstatus ohne Neuladen.

**Verifikation:** 22 neue Regressionstests bestanden auf Windows und Linux;
vollständiger Linux-Lauf: 664 bestanden, 0 fehlgeschlagen, 0 übersprungen,
74,87 % Gesamt-Coverage. Alle 25 Node-Tests bestanden. Der neue isolierte
Edge-Browserlauf prüfte echte Downloads beider Formate, Sonderzeichen,
sichtbaren Fehler mit anschließend erfolgreichem Retry, Filter und Druckstatus.
Die vier vorhandenen Setdetail-Browserabläufe bestanden erneut einschließlich
beobachteter BFCache-Rückkehr und Minifigurenregression. Ruff, Formatprüfung,
JavaScript-Syntax und BasedPyright für Route/Etikettendienst bestanden.
Lokale Links der geänderten Dokumentation geprüft; `git diff --check` für
`brick_manager`, `tests` und `docs` ohne Fehler. Die bereits fremd geänderte
`poetry.lock` wurde nicht bearbeitet; ihr Gesamt-Diff meldet CRLF-Whitespace.

**Dokumentation und Grenzen:** [Benutzeranleitung](guides/user-guide.md),
[Softwaredesign](architecture/software-design.md#pdf-setetiketten),
[Referenzarchitektur](architecture/reference-architecture.md) und
[Testanleitung](guides/testing.md#pdf-setetiketten) aktualisiert. Ausschließlich
isolierte Testdatenbanken und temporäre Ausgaben; keine Produktivoperation und
kein Deployment. XML und Downloads wurden geprüft, kein physischer Druck oder
Öffnen in DrawIO. Nach einer erfolgreichen Dateierzeugung mit anschließendem
Commitfehler kann die Datei bestehen bleiben, der Druckstatus wird zurückgerollt.

## 2026-11-22 – Eigene Setdetailseite mit verlässlichem Speichern umgesetzt

**Ergebnis:** „View“ öffnet einen eigenen Arbeitsbereich für die physische
Setkopie mit Namen, Katalognummer und Box-ID. „Speichern“ bestätigt Mengen und
Status gemeinsam, erhält die Seite und Arbeitsposition und zeigt offene,
laufende, bestätigte oder fehlgeschlagene Änderungen. Beim Verlassen stehen
Speichern, Verwerfen und Weiterarbeiten zur Wahl. Neue Eingaben und Entwürfe
überstehen Speicherfehler; eine ältere Antwort überschreibt keine neueren Werte.

**Kontext und Minifiguren:** Die Rückkehr erhält Filter, Gruppierung, globale
Sortierung, Ergebnisseite, Seitengröße sowie Browserposition und Zeilenfokus.
Browser-Zurück lädt veraltete Ergebnisse neu; entfallene Treffer und Seiten
werden erklärt beziehungsweise korrigiert. Minifiguren-Mengenfilter und
Sammelaktionen verwenden Sollmengen statt falscher Spaltennummern. Verdeckte
Zeilen werden in der Sammelbestätigung genannt, kopieneigene nicht zugeordnete
Minifigurenteile bleiben bearbeitbar. Die neue Seite verwendet einheitlich
explizites Speichern; vorhandene JSON-, Einzelmengen- und Legacy-Schreibverträge
bleiben erhalten. Keine Schema- oder Figurenzuordnungsänderung.

**Architektur und Dokumentation:** Der Blueprint bleibt HTTP-/Transaktionsgrenze;
Inventarlesemodell und Validierung liegen in `set_maintenance_service.py`, erlaubter
Listenkontext und SQL-Sortierung in `set_navigation_service.py`. Der neue Browser-
Controller hält den Entwurf bis zur bestätigten Transaktion. Aktuelle Bedienung,
Komponenten und Grenzen sind in [Benutzeranleitung](guides/user-guide.md),
[Softwaredesign](architecture/software-design.md),
[Referenzarchitektur](architecture/reference-architecture.md),
[High-Level-Design](architecture/high-level-design.md),
[Architekturentscheidungen](architecture/decisions.md) und dem
[Analyse-/Umsetzungsplan](plans/architecture-usability-improvements.md) gepflegt.

**Verifikation:** Zwei neue Routenregressionen scheiterten zunächst auf dem
archivierten Ausgangsstand (GET/POST 404) und bestanden nach der Umsetzung.
31 neue Detailprüfungen; vollständige Linux-Suite 642 bestanden, 0 fehlgeschlagen,
0 übersprungen, 74,46 % Coverage. Alle 25 Node-Prüfungen bestanden. Vier
umfangreiche Edge-Abläufe bestanden einschließlich echter beobachteter BFCache-
Rückkehr, Filter-/Seite-2-Kontext, wiederholtem Save, falschen Eingaben,
Netzwerkfehler mit Tastatur-Retry, Suche-Enter ohne Speichern, Sammelvorschau und
Entwurfsentscheidungen. Zusätzlicher Check verlorener Bestätigungsantworten
bestanden. Der Ladecheck für 3 versus 203 Inventarzeilen verwendete jeweils
6 SELECTs. Ruff/Format und BasedPyright für die Backenddateien bestanden.
Desktop-/390-Pixel-Ansicht geprüft; kein Dokumentüberlauf bei 390 Pixeln auch mit
der tatsächlichen Bootstrap-CSS.

**Grenzen:** Keine Produktivdaten für Schreibprüfungen verwendet, keine
Produktiv-App gestartet und kein Rollout. Keine echte Safari-/iPad- oder
Screenreader-Abnahme. Paralleländerungen unabhängiger Browser bleiben beim
bisherigen Last-Writer-Verhalten. Der alte Lagerort-Textdialog wird auf der
neuen Seite nicht angeboten; die Lagerverwaltung ist dafür der Einstieg.

## 2026-11-22 – Usability- und UX-Analyse der Setpflege

**Ergebnis:** Die Analyse bestätigt den gemeldeten Verlust von Filter- und
Arbeitskontext nach „Save Changes“. Zwei unabhängige Rollenreviews und ein
isolierter Edge-Ablauf verglichen Inline-Ansicht, eigene Detailseite,
Master-Detail und Modal. Empfohlen ist eine eigene Arbeitsseite pro physischer
Setkopie mit getrennten Aktionen für Speichern und Rückkehr, sichtbarer
Boxidentität und einer gemeinsamen verlässlichen Speicheranzeige.
Weitere Befunde betreffen Minifiguren-Sammelaktionen/Fehlteilefilter,
Fehler-/Entwurfserhalt, veraltete Listenwerte, globale Sortierung,
Lagerortvorbelegung, Tastatur und schmale Bildschirme. Prioritäten,
Kontraktgrenzen und Abnahmeszenarien stehen im
[Setpflege-Vorschlag](plans/architecture-usability-improvements.md#vorschlag-setpflege-als-eigener-arbeitsbereich-22-november-2026),
der im Dokumentationsindex verlinkt ist.

**Nachweis:** 24 bestehende Node-Prüfungen bestanden. Der temporäre Browserlauf
nutzte die gemeinsame Test-App, In-memory-SQLite und 26 synthetische Kopien.
Er reproduzierte den nackten Listenredirect bei Erfolg und Validierungsfehler,
bestätigte gespeicherte Mengen/Status, den unterschiedlichen internen Rückweg,
die fehlende Detailadresse und Minifigurenprobleme. Bei 390 Pixel Bildschirmbreite
wurden 650 Pixel Dokumentbreite gemessen. Der erfolgreiche Lauf hatte keine
JavaScript-Fehler. Keine Produktivdaten verändert oder Produktiv-App gestartet.

**Grenzen:** Vorschlag, keine Implementierung und kein Deployment. Keine echten
Nutzertests, Screenreader-/iPad-Abnahme oder Live-Leistungsmessung. Aktuelle
Benutzeranleitung, Softwaredesign und Architekturentscheidungen bleiben beim
umgesetzten Iststand; ein angenommener Entwurf wird erst mit dessen Umsetzung
in diese Referenzen übernommen.

## 2026-11-21 – Filter der Setpflege auf dem laufenden Server überprüft

**Ergebnis:** Ein unabhängiger Testagent reproduzierte das Verhalten des
GET-Filterformulars in einem isolierten Edge-Lauf und auf dem vom Nutzer
genannten laufenden Server. Dreamzzz ergab 38 Treffer; Auswahl von „Sealed“
allein änderte weder URL noch Tabelle. Nach „Apply filters“ blieben 8 versiegelte
Sets, mit einer passenden Box-ID und erneutem Absenden genau 1. Nicht vorhandene
Boxen lieferten 0 Treffer. Status und Boxnummer werden mit dem Thema kombiniert.
Die Übersichtskarten bleiben bewusst sammlungsweit und sind kein Filterzähler.

**Ursache und Nachweis:** `set_maintenance.js` überspringt beim aktuellen
Filterformular die alte Sofortfilterung; Änderungen werden erst mit dem
GET-Formular abgeschickt. 24 isolierte Browsernavigationen prüften Suchtext,
Boxnummer, Thema, alle sieben Statuswerte, Inventar, Etiketten und Gruppierung.
Zusätzlich bestanden 9 fokussierte UI-Vertragstests, 18 wurden abgewählt.
Die Live-Browserprüfung verwendete ausschließlich lesende GET-Anfragen.
Keine Filterlogik verändert, da dieser Auftrag eine genaue Überprüfung verlangt.
Keine weitere Referenzänderung: Das bestehende Absendeverhalten bleibt erhalten.

## 2026-11-21 – Integrationsstand für main und Docker freigegeben

**Umfang:** Der Nutzer beauftragt die Übernahme aller vorhandenen Änderungen
nach `main` und die Überwachung des dadurch ausgelösten Docker-Workflows.
Der Integrationsstand enthält die Sammlungsstabilisierung, getrennte
Lagerarbeitsseiten, Kategorienamen und Fehlerzustände, zusätzliche Boxetiketten,
Browserregressionen sowie die vorhandenen SQLite-Editor-Empfehlungen und den
aktualisierten Dependency-Lock. Die jeweiligen Fachänderungen sind in den
vorherigen Einträgen und der [Lageranleitung](guides/warehouse.md) beschrieben.

**Lokale Freigabeprüfung:** Vollständiger Windows-Lauf mit UTF-8: 611 Tests,
609 bestanden, 2 fehlgeschlagen, 0 übersprungen; Gesamt-Coverage 73,25 %.
Die beiden Fehler betreffen fehlende Windows-Symlinkrechte und den unter
Windows unzugänglichen Linux-Interpreter der vorhandenen `.venv`.
Poetry-Lock-Prüfung und sämtliche anwendbaren Pre-Commit-Prüfungen bestanden.
Für Python wurde der bereits dokumentierte externe Prüfinterpreter verwendet.
Eine leere temporäre Git-Konfigurationsvariable musste nur im Prüfprozess
neutralisiert werden; die Repository-Konfiguration blieb unverändert.

**Linux-Nachweis:** Anschließend dieselbe vollständige Suite mit Python 3.12.16
und den exakt gelockten Abhängigkeiten in einer separaten virtuellen Umgebung
im Linux-Container ausgeführt: 611 bestanden, 0 fehlgeschlagen, 0 übersprungen,
73,22 % Gesamt-Coverage. Die beiden Windowsfehler sind dort nicht vorhanden.
Die Testdatenbanken bleiben durch die gemeinsamen Fixtures temporär isoliert.

**Veröffentlichungsgrenze:** Der Workflow baut nach bestandenen Linux-Tests
`kornhaas/bricks_manager` für AMD64 und ARM64, veröffentlicht die Branch-/Latest-Tags
und prüft den Containerstart samt Health-Endpunkt. Der Job „Deploy“ erzeugt nur
einen Hinweis; ein automatischer Neustart des Produktivservers ist nicht
konfiguriert. Der neue Workflowlauf ist bei Erstellung dieses Eintrags noch
nicht abgeschlossen; sein Ergebnis wird im zugehörigen Chat nachverfolgt.
Keine Produktivmigration oder Produktivdatenänderung ist Teil dieses Auftrags.

## 2026-11-21 – Alte Serverantwort nicht mehr als leeren Katalog anzeigen

**Ergebnis:** Die Kategorieauswahl unterscheidet eine ausdrücklich leere
Kategorienliste von einem fehlenden Antwortfeld. Bei älterem Servercode zeigt
sie einen Lade-/Aktualisierungshinweis, sperrt das Speichern und fordert keinen
Neuimport. Nach vollständiger Antwort ist die Auswahl wieder nutzbar. Bei
fehlender Namensinformation behauptet auch die Regelübersicht nicht mehr,
die Kategorie sei aus dem Katalog entfernt worden.

**Verifikation:** Der isolierte Edge-Browserlauf bestand elf Abläufe ohne
JavaScript-Fehler. Neu geprüft wurden fehlende und leere Kategorienantworten,
die jeweils passende Meldung, gesperrtes Speichern und Wiederherstellung nach
erneutem Laden der vollständigen Antwort. Ruff und JavaScript-Syntax geprüft;
die Änderungen an [Lageranleitung](guides/warehouse.md) und
[Softwaredesign](architecture/software-design.md) beschreiben diese Unterscheidung.
Kein Import, kein Serverneustart und kein Zugriff mit Schreibrechten auf die
Produktivsammlung. Die laufende Anwendung muss für die Namensauswahl weiterhin
den bereits implementierten aktuellen Python-Code laden.

## 2026-11-21 – Fehlende Kategorieauswahl im laufenden Server eingegrenzt

**Diagnose:** Die verfügbare Produktivdatenbank enthält 76 Kategorien mit Namen
(`rebrickable_part_categories`). Die laufende, über den lokalen Port 5000
erreichbare Anwendung liefert bei `GET /warehouse/settings` dagegen noch kein
`categories`-Feld. Der aktuelle Quellcode liefert dieses Feld bereits. Damit
verwendet die neue Oberfläche eine ältere Serverantwort und deutet das fehlende
Feld irreführend als leeren Katalog. Ein erneuter Katalogimport ist nicht nötig;
der laufende Server muss den aktualisierten Python-Code laden.

**Nachweis und Grenzen:** SQLite ausschließlich mit `mode=ro` und
`PRAGMA query_only=ON` gelesen; Anzahl und Namensbeispiele mit einer lesenden
HTTP-Antwort sowie dem vorhandenen Quellcode verglichen. Kein Import, kein
Anwendungsneustart und keine Datenänderung ausgeführt. Keine neuen Tests oder
Referenzänderungen, da dieser Auftrag die Laufzeitabweichung diagnostiziert
und kein neues Verhalten implementiert.

## 2026-11-21 – Kategorienamen in Lagerregeln statt ID-Eingabe

**Ergebnis und Grund:** Kategorieziele verwenden eine alphabetische Auswahl
der importierten Kategorienamen statt eines Zahlenfelds. Auch gespeicherte
Zuordnungen zeigen den Namen, damit keine internen IDs bekannt sein müssen.
Ohne Kategorien erklärt ein Hinweis den fehlenden Teilekatalog und sperrt
das Speichern. Der vorhandene numerische Schreibvertrag und gespeicherte
Zuordnungen bleiben unverändert; die Einstellungen liefern lediglich zusätzliche
Katalog- und Namensfelder. Details in [Lageranleitung](guides/warehouse.md)
und [Softwaredesign](architecture/software-design.md).

**Verifikation:** 32 fokussierte Pythonprüfungen bestanden, darunter zwei neue
Regressionen für Kategorienamen, leeren Katalog, numerisches Speichern und
unbekannte Kategorien. Der isolierte Edge-Browserlauf bestand zehn Abläufe,
einschließlich Auswahl nach sichtbarem Namen, Speichern und Anzeige der Regel.
Ruff-Lint, Python-Format und JavaScript-Syntax geprüft. Keine Produktivdaten
verwendet. Kein vollständiger Suite-Lauf für diese begrenzte UI-/Antwortergänzung;
die zuvor dokumentierten Umgebungsgrenzen gelten weiterhin.

## 2026-11-21 – Lagerverwaltung nach Aufgaben aufgeteilt

**Ergebnis:** Die bisherige Sammelseite wurde in Übersicht, Einlagern,
Aufräumen, Boxgrößen, Regale/Fächer, Bestandserfassung und Regeln aufgeteilt.
Die Übersicht konzentriert sich auf Fach, Boxen, Inhalte und Etiketten.
Bestätigte Boxkarten zeigen bis zu drei Inhaltsvarianten direkt als Vorschau.
Eigene Konfigurationsseiten zeigen vorhandene Größen und Lagerorte mit
Bearbeitungsaktionen. Fachlabels lassen sich gezielt auswählen und als
zuschneidbare Papierkarten drucken. Gleichmäßige Fachhöhen erhalten ein einfaches
Eingabefeld; abweichende Messprofile bleiben als erweiterte Option verfügbar.
Bewegungen zeigen nur passende Pflichtfelder. Alte Zuordnungen öffnen die
Bestandserfassung mit Inhalts-ID; Details und Fachkontext bleiben erreichbar.

**Grund und Architektur:** Ein unabhängiger UX-Rollenreview bestätigte die
Überladung durch gleichzeitig angebotene Aufgaben. Die Umsetzung erhält den
Warehouse-Blueprint, Services und JSON-Verträge und rendert je URL nur die
zugehörigen Formulare. Formularbindung und zusätzliche Datenabfragen richten
sich nach der aktuellen Seite. Ein separater Testagent prüfte die Integration.
Kein Datenmodell, keine Migration und keine Produktivdaten wurden verändert.
Dokumentiert in [Lageranleitung](guides/warehouse.md),
[Benutzeranleitung](guides/user-guide.md), [Softwaredesign](architecture/software-design.md),
[Referenzarchitektur](architecture/reference-architecture.md),
[High-Level-Design](architecture/high-level-design.md) und
[Architekturentscheidungen](architecture/decisions.md).

**Verifikation:** 105 fokussierte Seiten-, Routen-, Altzuordnungs- und
Etikettenprüfungen sowie 52 Struktur-/Bewegungs-/Vorschlagsprüfungen bestanden.
16 neue Seitenprüfungen sichern Aufgabentrennung, Navigation, eindeutige IDs,
Sitzungstoken und deaktivierte Einstiege. Alle 25 bestehenden Node-Tests
bestanden. Python-Lint und Formatprüfung der geänderten Routen-/Testdateien
sowie JavaScript-Syntax sind erfolgreich.
Der volle Lauf sammelte 609 Tests: 606 bestanden, 3 fehlgeschlagen,
0 übersprungen; Coverage 73,22 %. Die Fehler betreffen fehlende Windows-Rechte
für Symlinks, das Lesen einer UTF-8-Workflowdatei als cp1252 und einen unter
Windows unzugänglichen Linux-Interpreter in der vorhandenen `.venv`.
Der Workflowtest bestand im separaten Nachlauf mit `PYTHONUTF8=1`.
Poetry lief mit deaktivierter lokaler Venv-Auswahl im vorhandenen Python 3.13;
die beschädigte lokale `.venv` wurde nicht repariert. BasedPyright ist in
diesem Prüfinterpreter nicht verfügbar.

**Grenzen:** Automatisierte Browserprüfungen verwenden ausschließlich die
isolierte Testanwendung und temporäre Daten. Quelltextreview und Browserprüfung
ersetzen keinen Nutzertest mit der realen Sammlung und keinen Papier-Probedruck.
Der neue Edge-Browserlauf bestand neun Abläufe, einschließlich echter
Einlagerung von sieben Test-Bricks über Entwurf, Reservierung und physische
Bestätigung, Formularrücksetzung, gezieltem Fachlabeldruck und fachübergreifenden
Boxlinks. Die drei bisherigen Lager-Browserläufe bestanden ebenfalls
(acht Lagerabläufe, Altzuordnungen und Etiketten einschließlich Fehlerpfaden).
Desktop und 390-Pixel-Ansicht wurden zusätzlich visuell geprüft.
Lokale Dateilinks der geänderten Markdown-Dokumente sind geprüft.

## 2026-11-20 – Kompaktes Boxetikettenformat ergänzt

**Ergebnis:** Die Etikettenauswahl unterstützt zusätzlich Avery Zweckform 3657
mit 40 Etiketten pro A4-Bogen (4 × 10, 48,5 × 25,4 mm). Bogenraster,
Startposition, freie-Platz-Anzeige, Kalibrierlinien, Dateinamen sowie der Druck
vorgemerkter Etiketten verwenden das ausgewählte Format. Das kompakte Layout
zeigt Boxnummer, ein Bild des ersten Inhalts, dessen Teilenummer und eine
Zusammenfassung weiterer Inhalte. Avery 3474 bleibt unverändert vorausgewählt.

**Grund und Nachweis:** Kleine Behälter benötigen ein zweites, kleineres
Etikettenformat. Die Herstellerseite für [Avery Zweckform 3657](https://www.avery-zweckform.com/produkt/universal-etiketten-3657)
bestätigt Maße und 40 Etiketten pro Bogen. Ergänzte Service- und Routentests
prüfen PDF-Erzeugung, das 4-×-10-Raster, Position 40 und das Bild des ersten
Inhalts. 76 fokussierte Service-, Routen- und Vormerkungstests bestanden mit dem vorhandenen
Systeminterpreter; Python-/JavaScript-Syntax, Ruff und Diff-Whitespace sind
ebenfalls geprüft. Poetry konnte die vorhandene, gesperrte `.venv` nicht
reparieren. Kein Datenmodell, keine Migration und keine Produktivdaten sind
betroffen.

**Oberfläche:** Der Bereich für vorgemerkte Neudrucke und der Etikettendruck
teilen jetzt eine zentrierte Arbeitsfläche und gleichartige Karten. Sichtbare
Beschriftungen und Rückmeldungen des Etikettendrucks sind auf Deutsch
vereinheitlicht; die Tabelle bleibt bei Bedarf scrollbar.

## 2026-11-15 – Erste testgetriebene Architektur-/Usability-Welle

**Auftrag und Review:** Projektweite Sichtung anhand des sauberen Stands `ac40f74` aus Architektur-, Nutzer- und Usability-Perspektive. Zwei unabhängige Rollenreviews lieferten Quellcodebefunde und gezielte Nachweise; der koordinierende Agent integrierte Umsetzung und Dokumentation. Priorisierung und noch offene Altlasten stehen im [Verbesserungsplan](plans/architecture-usability-improvements.md). Die Sichtung ist kein vollständiger Sicherheits-/Nutzertest und keine Behauptung, sämtliche Altlasten beseitigt zu haben.

**Umgesetzt:** (1) Geplante Backups nutzen konsistente SQLite-Snapshots statt Dateikopie, die tatsächliche Engine-Quelle, kollisionsfreie Namen und gezielte Rotation. (2) Dashboard-Mengen verwenden Typ und ID, lösen Batches vor Mutation vollständig auf und bestätigen tatsächliche Werte. Eindeutige Altpayloads bleiben gültig; mehrdeutige, fehlende oder doppelte Ziele verändern keine Teilbestände. Einzeländerungen runden keine Dezimalwerte still ab und weisen unbekannte Typen zurück. (3) Setpflege und Dashboard speichern serialisiert, erhalten neueste Eingaben und zeigen bleibende Fehler/Retry. Formularabschluss wartet auf ausstehende Änderungen und kann nach Setwechsel kein anderes Formular absenden. Der alte Dashboard-Inline-Autosave wurde entfernt. (4) Setlisten berechnen skalare Seitensummen statt sämtliche Inventarobjekte zu laden; Themenfilter und Zeilenthema sind getrennt. (5) Minifiguren-/Teiltexte werden als Text escaped und RGB-Werte validiert. (6) Der auskommentierte Pytest-Aufruf im Docker-Vorjob ist wieder aktiv und sperrt Veröffentlichung bei Testfehlern.

**TDD-Nachweise:** 13 Parent-Regressionen zuerst rot; sechs zusätzliche Fehler bei Einzelwerten reproduziert. Das Backup-Review belegte WAL-Verlust, falsche relative Quelldatei und Löschung fremder Sicherungen vor der Korrektur; anschließend 13 Backupfälle grün. Die neuen JavaScript-Tests reproduzierten Mengenrennen und Markup-Interpretation vor deren Korrektur. Der CI-Vertragstest scheiterte vor Aktivierung des Testschritts. Integriert 70 fokussierte Pythonprüfungen vor dem abschließenden Gate-Test bestanden.

**Abschlussprüfung:** Nach allen Änderungen **589 Python-Tests bestanden, keine Fehler/Skips, 73,06 % Coverage**. 25 Node-Prüfungen bestanden, darunter vorhandene Tastaturnavigation, 13 Set-Speicherfälle, drei Renderingfälle und der Dashboard-Harness. Gezielter echter Dashboard-Browserlauf mit temporärer Datenbank bestätigt kollidierende IDs, verzögerte Writes, Fehler/Retry, Dezimalprüfung, Clamping und unveränderten anderen Bestand. Zwei unabhängige isolierte Chromiumprüfungen bestätigten Setmengen-/Bulkabschluss und wörtliche Katalogdarstellung. Externe Requests bzw. unveränderte DataTables-Initialisierung wurden ausdrücklich gestubbt. Ruff projektweit, Formatprüfung (108 Dateien), BasedPyright ohne Fehler/Warnungen, JS-Syntax, lokale Dokumentverweise und Diff-Whitespace erfolgreich. Wheel und Quellpaket erfolgreich aus isoliertem Quellbaum gebaut und ohne Datenbank-/`.env`-Dateien geprüft.

**Messung und Dokumentation:** Synthetischer isolierter Setlistenfall mit 30 Sets/6.000 Teilezeilen: 6.000 auf 0 geladene Teileobjekte, 10 auf 9 Queries, ein Vergleichslauf 0,1891 auf 0,0979 Sekunden. Keine Live-Messung und keine garantierte Zeitgrenze. Architektur, Entscheidungen, High-Level-Design, Softwaredesign, Benutzer-/Testanleitung und Backup-Konfiguration aktualisiert. Kein Datenmodell oder Migrationsartefakt geändert; eine neue Schemamigration ist nicht erforderlich.

**Grenzen und Arbeitsstand:** Erste Welle lokal auf `refactor/collection-stability` zur Prüfung zusammengefasst; nicht nach `main` übernommen oder veröffentlicht. Keine Live-Datenbank geöffnet, kein bestehender Server gestartet/neu gestartet, keine Synchronisation und keine Remote-Pipeline ausgelöst. Unabhängige gleichzeitige Browseränderungen sind weiterhin ohne datenbankgestützte Versionsprüfung; weitere asynchrone Navigationsrennen, langsame Detail-/Lagerpfade, Queue-Isolation und explizitere Initialisierung bleiben priorisiert im Plan. Reale Nutzerbeobachtung, Produktions-Rollout und aktueller Remote-Containerbuild benötigen einen eigenen Schritt.

## 2026-11-15 – Push freigegeben und GitHub-Builds erfolgreich geprüft

**Freigabe und Ergebnis:** Der Nutzer hat Push und anschließende Buildprüfung einschließlich Docker-Image-Veröffentlichung ausdrücklich bestätigt. `main` mit Commit `c6b4b0e` wurde ohne Force-Push übertragen. Der reguläre Pre-push-Hook bestand erneut **554 Tests**, ohne Fehler/Skips, mit **72,24 % Coverage**. Keine Hook-Umgehung.

**GitHub-Nachweise:** [Python-Tests](https://github.com/Kornhaas/Brick_Manager/actions/runs/43744852911), [Pylint-Workflow](https://github.com/Kornhaas/Brick_Manager/actions/runs/43744852642), [Codacy](https://github.com/Kornhaas/Brick_Manager/actions/runs/43744852831) und [Docker-Workflow](https://github.com/Kornhaas/Brick_Manager/actions/runs/43744852562) erfolgreich abgeschlossen. Docker-Jobs für Build/Push, anschließenden Containerstart mit Healthcheck und Trivy-Scan sind erfolgreich. Der Job namens „Deploy“ gibt ausschließlich eine Bereitstellungsinformation aus; der Workflow enthält keinen aktiven Server-Deployment-Schritt. Auch die automatisch gestarteten Dependabot-Läufe waren erfolgreich.

**Veröffentlichtes Artefakt:** Multiarch-Image für `linux/amd64` und `linux/arm64` unter `kornhaas/bricks_manager:main` und `:latest`, Manifest-Digest `sha256:2551531470ef5087dc7a84090d6dd16bf9c25e32e53271180565a228f41bd8e4`. Nachgewiesen durch erfolgreiche Buildjobs und deren Publikationslogs, nicht durch einen lokalen Dockerbuild. Der Healthcheck läuft im frischen GitHub-Testcontainer; es wurden keine Live-Daten eingebunden. Lokale Live-Daten und lokaler bzw. entfernter Anwendungsserver wurden nicht verändert.

**Einordnung:** Pylint ist im bestehenden Workflow nicht blockierend; ein grüner Lauf bedeutet nicht, dass sämtliche Pylint-Hinweise behoben wurden. Ein erfolgreicher Scan ist kein vollständiger Sicherheitsaudit. Keine Änderung an Anwendungscode oder Workflow für diese Prüfung erforderlich. Testanleitung und Logbuch enthalten die Nachweise.

## 2026-11-15 – Lokale Builds des zusammengeführten Commits geprüft

**Ergebnis:** `poetry check --lock` für `4c8bcea` erfolgreich. Wheel und Quellpaket aus einem sauberen Git-Archiv gebaut; 99 Pythondateien im Wheel kompilieren. Original-Lagermigration und neuer Bildindex sind bytegleich enthalten. README und neue Migration sind im Quellpaket vorhanden; beide Archive enthalten keine Datenbank oder `.env`. Der langsame erste Workspace-Build wurde beendet und durch den erfolgreichen isolierten Build ersetzt. Testanleitung ergänzt und lokale Dokumentverweise geprüft.

**Grenzen und nächster Schritt:** Kein lokales Docker-/Podman-/BuildKit-Werkzeug vorhanden. GitHub bestätigt null Workflow-Läufe für den neuen Commit; der entfernte `main` steht weiterhin auf `845921b`, dessen vorhandene Läufe erfolgreich sind. Das bestätigt noch nicht den neuen Stand. Ein Push würde auch das Docker-Image veröffentlichen und ist für diese Prüfung noch nicht freigegeben. Keine Live-Datenbank geöffnet, keine Anwendung gestartet und kein Server verändert. Die vorherigen 554 erfolgreichen Tests wurden für die reine Paketprüfung nicht wiederholt.

## 2026-11-15 – Lagerverbesserungen für lokale Übernahme nach main zusammengefasst

**Auftrag und Stand:** Alle offenen Projektänderungen auf `feat/warehouse-overview-reprints` zusammengefasst: vorhandene Lagerinhalte, Teilevorschauen in Karten/Details, Spaltennummerierung, dauerhafte Etikettenvormerkungen mit Sammeldruck, fachweise Datenabfrage und Bildindex sowie Startauswahl/Cachekorrektur. Zugehörige Regressionen, Betriebsgrenzen für Live-Daten und zentrale Dokumentation gehören zum selben Commit. Ziel ist die vom Nutzer beauftragte lokale Fast-forward-Übernahme nach `main`; kein Push oder Deployment.

**Abschlussprüfung:** Vollständige Suite erneut auf isolierten temporären Datenbanken ausgeführt: **554 bestanden, 0 fehlgeschlagen, 0 übersprungen, 72,24 % Coverage**. Projektweites BasedPyright ohne Fehler/Warnungen, JavaScript-Syntax beider betroffener Dateien und alle anwendbaren Pre-commit-Hooks erfolgreich. Geprüfte Dateiliste enthält keine Datenbank oder `.env`; die bereits angewendete Originalmigration ist unverändert. Lokale Dokumentverweise und Diff-Whitespace geprüft. Keine Live-Datenbank geöffnet, keine Migration ausgeführt und keinen lokalen oder entfernten Server gestartet/neu gestartet. Die vorher dokumentierten Browser-/Build-Nachweise bleiben gültig und wurden für den Git-Vorgang nicht erneut ausgeführt.

## 2026-11-15 – Serverstandort und Live-Daten getrennt

**Präzisierung durch den Nutzer:** Der eigentliche Server läuft anderswo. Hier sind die Live-Daten verfügbar; die hier gestarteten lokalen Flask-Prozesse sind nicht mit diesem Server gleichzusetzen. Die vorherige Dokumentation zur Produktionszuordnung ist in diesem Sinn zu lesen. Repository-Anweisungen und Konfigurationsreferenz entsprechend präzisiert. Der Schutz der Daten gilt unabhängig vom Standort des ausführenden Prozesses.

**Prüfung:** Nur Dokumentation geändert, Diff-Whitespace geprüft. Keine Datenbank geöffnet und keinen lokalen oder entfernten Server verändert. Kein Anwendungstest für diese textliche Präzisierung erforderlich.

## 2026-11-15 – Produktionszuordnung der echten Sammlung klargestellt

**Korrektur:** Der Nutzer bestätigt ausdrücklich, dass `data/instance/brick_manager.db` (Alias `/app/data/instance/brick_manager.db`) die Produktivdatenbank ist. Die bisherigen Einträge und Meldungen, die diese Datei als Entwicklungsdatenbank bezeichneten, enthalten eine falsche Umgebungszuordnung. Sie bleiben als historische Aufzeichnung erhalten und sind keine Freigabe für weitere Produktionsoperationen.

**Bereits erfolgt:** Die physische Lagermigration und später die Inventarbild-Indexmigration wurden bereits auf dieser Datei ausgeführt; außerdem wurde die Anwendung mehrfach dagegen neu gestartet. Beim letzten Indexschritt wurden Sicherung und Testkopie erstellt und nach Anwendung unveränderte Tabellenzeilenzahlen und Fingerabdrücke der sammlungseigenen Daten sowie erhaltene ursprüngliche Journalzeilen und Fremdschlüssellücken bestätigt. Das ändert die falsche Einstufung nicht.

**Verbindliche Grenze:** Produktionspfad und gesonderte Auftragsanforderung für Migrationen, Schreiben und Anwendungsstarts/-neustarts in `AGENTS.md` und Konfigurationsreferenz festgehalten. Weitere Tests ausschließlich mit temporären Datenbanken oder wegwerfbaren Kopien. Nur Dokumentation geändert; keine Datenbank geöffnet, kein Server verändert und keine Migration ausgeführt. Lokalen Dokumentverweis und Diff-Whitespace geprüft; keine Anwendungstests für diese Dokumentationskorrektur erforderlich.

## 2026-11-15 – Startwert der Fachauswahl und Scriptcache korrigiert

**Ursache und Ergebnis:** Das anfängliche HTML enthielt weiterhin „Alle Fächer“, bevor die asynchrone Fachauswahl gesetzt wurde. Es zeigt jetzt zunächst die deaktivierte Auswahl „Fach wird geladen …“, danach das letzte bzw. erste vorhandene Fach. Ohne Fächer erscheint „Noch kein Fach erfasst“. Die Script-URL enthält die tatsächliche Dateiänderungszeit als Versionskennung, damit ältere gecachte Fassungen nicht weiterverwendet werden. Lageranleitung aktualisiert; kein Schema-/Datenwechsel.

**Prüfung:** 27 Warehouse-Vertragstests bestanden, darunter ein neuer Test des anfänglichen HTML und der versionierten Script-URL. Der erweiterte isolierte Browserlauf hält die Startdatenantwort bewusst zurück und bestätigt den Ladeplatzhalter ohne „Alle Fächer“; danach bestehende Tests für Einzelfachstart, gespeicherte Auswahl, ungültige ID, manuelle Gesamtansicht und Zuordnung bestanden. Ruff, Formatprüfung, JavaScript-Syntax, statische Analyse, Dokumentverweise und Diff-Whitespace geprüft. Keine erneute vollständige Python-Suite für diese begrenzte HTML-/Cachekorrektur ausgeführt; letzter Gesamtlauf bleibt 553 bestanden. Entwicklungsserver mit derselben Sammlungsdatei neu gestartet. Lesende Live-Prüfung bestätigt den HTML-Ladeplatzhalter, die versionierte Script-URL und nach Laden konkret „Aktiv / Regal 1 / Fach 1“ statt Gesamtansicht.

## 2026-11-15 – Datenabfrage und Bildsuche der Lagerübersicht beschleunigt

**Messbare Ursache:** Die vollständige Datenantwort benötigte im Nutzerbrowser etwa 18 Sekunden und 3 MB. Lesendes Profiling derselben Entwicklungsdatenbank ergab 14,078 Sekunden, davon 13,532 Sekunden in der Inventarbild-SQL-Abfrage. Ein passender Lookup-Index fehlte; die bisherige Fachauswahl begrenzte lediglich den DOM-Aufbau.

**Umsetzung:** Additiver Covering Index `ix_inventory_part_color_image` über Teil/Farbe/Bild-URL, in Modell und neuer unveränderlicher SQL-Migration. Der Browser verwendet einen fachweisen Startvertrag; Altinhalte anderer Fächer werden nicht katalogangereichert oder übertragen. Globale Zähler und ungeklärte Gruppen bleiben sichtbar, deren Inhalte werden erst beim Öffnen geladen. Die globale Inhaltsauswahl für Bearbeitung wird erst bei Bedarf geladen. Bestätigte Einheiten bleiben für Navigation/Bewegung verfügbar. Gesamtansicht und bisheriger vollständiger Datenvertrag sind weiterhin explizit nutzbar. Antwortgenerationen verhindern überholte Fachwechselantworten; Archivaktionen warten auf den abgeschlossenen Fachwechsel.

**Sicherung und vorhandene Daten:** Vorher konsistente Sicherung `data/instance/backups/brick_manager-before-image-index-1794759517681739236.db`. Migration samt Wiederholung auf einer lokalen Kopie geprüft: sämtliche Tabellenzeilenzahlen, Fingerabdrücke der sammlungseigenen Tabellen, ursprüngliche Journalzeilen und bestehende 127 Fremdschlüssellücken unverändert. Danach ausschließlich den Index in die freigegebene Entwicklungsdatenbank übernommen und dieselben Vergleiche gegen deren unmittelbaren Vorzustand erfolgreich wiederholt. Die Original-Lagermigration behält ihre SHA-256-Prüfsumme; das Journal enthält jetzt drei Artefakte. Keine Bestandsbereinigung, kein Reset und keine Produktionsänderung. Der Covering Index belegt zusätzlichen Speicher und wird bei Inventaränderungen mitgepflegt.

**Prüfung:** 19 gezielte Migrations-/Übersichtstests bestanden. Abschließender Gesamtlauf nach Anpassung der beiden erwarteten Migrationszahlen: **553 bestanden, 0 fehlgeschlagen, 0 übersprungen, 72,24 % Coverage**. Alle drei isolierten Browserabläufe erfolgreich; voller Warehouse-Lauf nach Absicherung des Fachwechsels und Legacy-Lauf nach abschließender Oberflächenkorrektur erneut bestanden. Projektweites Ruff, Formatprüfung von Anwendung/Tests (101 Dateien), BasedPyright ohne Fehler/Warnungen, JavaScript-Syntax und Diff-Whitespace erfolgreich. Wheel gebaut und neue Migration im Artefakt nachgewiesen. Softwaredesign, Schemareferenz, Lageranleitung, Testanleitung und Abnahmenachweis aktualisiert; lokale Dateiverweise geprüft.

**Messung und Grenzen:** Auf der lokalen Datenbankkopie benötigt die fachweise Aufbereitung einschließlich JSON 0,064 Sekunden und 243.129 Byte statt 3.239.918 Byte der Gesamtansicht. Nach Neustart des echten Entwicklungsservers lieferte die fachweise HTTP-Antwort 222.120 Byte: erster Aufruf 0,635 Sekunden, zwei Folgeaufrufe 0,349 bzw. 0,379 Sekunden, bei weiterhin 2.935 globalen Inhaltszeilen. Die niedrigere Bytezahl ist die kompakte Flask-HTTP-Serialisierung. Die ausdrücklich angeforderte Gesamtantwort blieb auf dem eingebundenen Dateisystem mit 17,361 Sekunden und 2.981.187 Byte langsam; sie ist kein Startpfad mehr. Der rein lesende echte Browserlauf bestätigt fachweisen Start, keine vorgezogene Gesamt-Inhaltsabfrage, Fachwechsel, Wiederherstellung der Auswahl und keine JavaScript-Fehler. Dateisystem, Cache und Netzwerk beeinflussen die Werte; die Vor-Ort-Prüfungen bleiben unverändert.

## 2026-11-15 – Mit zuletzt gewähltem Fach starten

**Ergebnis:** Die Lageransicht startet mit dem zuletzt im Browser gewählten einzelnen Fach, sonst mit dem ersten numerisch sortierten Fach. Gelöschte IDs fallen auf das erste Fach zurück; gesperrter Browserspeicher verhindert die Nutzung nicht. „Alle Fächer“ bleibt manuell verfügbar und wird beim nächsten Besuch nicht automatisch wieder geöffnet. Nur Karten des Startfachs werden aufgebaut; die bestehende vollständige Datenabfrage bleibt bestehen. Keine Änderung an Sammlungsdaten oder Serverkonfiguration. Lageranleitung und Softwaredesign aktualisiert.

**Prüfung:** Erweiterter isolierter Legacy-Browserlauf bestätigt Einzelfach als Standard, Wiederherstellung nach Neuladen, ungültige gespeicherte ID und weiterhin nutzbare Gesamtansicht. Bestehender vollständiger Warehouse-Browserlauf ebenfalls bestanden, ohne JavaScript-Fehler. JavaScript-Syntax, Ruff/Formatprüfung des Browsertests, Dokumentverweise und Diff-Whitespace geprüft. Keine erneute vollständige Python-Suite für die reine Browserdarstellung ausgeführt. Zusätzlich rein lesend am laufenden Server bestätigt: ein Startfach mit zunächst 24 Karten, Auswahl eines anderen Fachs nach Neuladen wiederhergestellt. Die anfängliche Datenabfrage und das Laden externer Bilder können weiterhin Zeit benötigen.

## 2026-11-15 – Teilebilder in Behälterdetails

**Ergebnis:** Auch die Inhaltstabellen bestehender Beschriftungsgruppen und bestätigter Behälter zeigen jetzt eine eigene Bildspalte. Gemeinsame Bilddarstellung mit der Boxkarte erhält HTTP(S)-Prüfung, verzögertes Laden und Ersatzsymbol. Teilenamen bleiben sichtbar; Farbe, Menge und Überschriften werden nicht mitten im Wort getrennt. Schmale Ansichten scrollen innerhalb der Details. Lageranleitung und Softwaredesign ergänzt; keine Daten-/Schemaänderung.

**Prüfung:** Erweiterter isolierter Playwright-Lauf bestätigt ein tatsächlich geladenes Teilebild mit Name/Nummer in der geöffneten Detailtabelle und den weiterhin funktionierenden Etikettenablauf. Der bestehende Legacy-Browserlauf einschließlich Zuordnung sowie Desktop-/Mobilgrenzen bestand ebenfalls. JavaScript-Syntax, Ruff/Formatprüfung des geänderten Browsertests, lokale Dokumentverweise und Diff-Whitespace erfolgreich. Keine erneute vollständige Python-Suite für diese reine Darstellungsänderung ausgeführt; letzter Gesamtlauf bleibt 549 bestanden. Keine echten Bestandsdaten verändert.

## 2026-11-15 – Inventarbilder und dauerhafte Etikettenvormerkung

**Ursache und Ergebnis:** Fehlende Teile-Stammbilder führten zu Ersatzsymbolen, obwohl Inventardaten Bilder enthielten. Die gebündelte Inventarbildauswahl bevorzugt jetzt eine passende Farbe, dann Stammbild bzw. anderes verfügbares Inventarbild. Lesender Abgleich der freigegebenen Sammlung: 2.866 von 2.935 Lagerzeilen haben damit eine Bild-URL. Echte externe Bilder wurden in der laufenden Regalansicht erfolgreich geladen und visuell geprüft; fehlende Katalogbilder behalten ein Ersatzsymbol.

**Druckablauf:** Separate Checkbox „Etikett neu drucken“ auf bestehenden Boxgruppen und bestätigten Einheiten. Vormerkungen werden pro kanonischem Ziel in der vorhandenen Präferenztabelle gespeichert und bleiben über Neuladen/Seitenwechsel erhalten. Die bestehende Etikettenseite enthält eine gemeinsame PDF-Aktion und eine gesonderte Bestätigung des tatsächlichen Drucks. Ein Download oder Druckfehler entfernt keine Vormerkung. Generations- und Inhaltsprüfungen sowie eine atomare Bestätigung verhindern, dass ein älterer Download neuere Vormerkungen oder veränderte Boxen abhakt. Unvollständige Adressen sind erklärt gesperrt; veraltete Vormerkungen lassen sich separat entfernen. Bestehende manuelle Druckauswahlen bleiben erhalten.

**Daten und Dokumentation:** Kein Schemawechsel, keine Migration, kein Backfill und keine vorab gesetzten Häkchen in der echten Sammlung. Vorhandene Mengen, Rohbeschriftungen, Sammlungsdaten und Druckstatus bleiben erhalten. Softwaredesign, Schemareferenz (Präferenzschlüssel), Lageranleitung, Testanleitung und Abnahmenachweis aktualisiert. Die journalisierte Migration bleibt bytegleich.

**Verifikation:** 15 fokussierte Regressionen bestanden. Abschließender vollständiger Lauf **549 bestanden, 0 fehlgeschlagen, 0 übersprungen, 72,06 % Coverage**. Alle drei echten isolierten Browserläufe bestanden, einschließlich neuem vollständigem Vormerken-/PDF-/Bestätigungsablauf mit aktivem CSRF, echter PDF-Erzeugung und simulierter Downloadstörung. Externe PDF-Bildzugriffe wurden durch ein lokales Testbild ersetzt. Projektweites Ruff, Formatprüfung von Anwendung und Tests (101 Dateien), BasedPyright ohne Fehler/Warnungen, JavaScript-Syntax und Diff-Whitespace erfolgreich; lokale Dokumentverweise geprüft.

**Laufende Entwicklungsansicht und Grenzen:** Server mit der freigegebenen Sammlungsdatei neu gestartet. Reale Übersicht rein lesend auf Bilder, Checkboxen und unveränderte 2.935 Lagerzeilen geprüft. Die Druckseite zeigt die leere echte Vormerkliste und korrekt deaktivierte Aktionen. Beim absichtlichen Blockieren externer CDNs meldete die bestehende Druckseite zunächst fehlendes Bootstrap; mit explizitem Bootstrap-Teststub lief dieselbe lesende Seitenprüfung ohne JavaScript-Fehler. Keine echte Box markiert, kein Live-PDF erzeugt und kein physischer Druck ausgeführt. Externe Bildverfügbarkeit bleibt anbieterspezifisch; tatsächliche Etikettenausrichtung und Druckqualität sind vor Ort zu prüfen.

## 2026-11-15 – Teilevorschau und Nummerierung von unten nach oben

**Ergebnis:** Bestehende Boxkarten zeigen bis zu drei Teil-/Farbvarianten mit Bild oder Ersatzsymbol, Katalogname und Teilenummer; weitere Varianten bleiben über die Details zugänglich. Bild-URLs werden ausschließlich als HTTP(S) akzeptiert, verzögert und ohne Referrer geladen. In der Regalfront beginnt die Anzeige unten links, zählt nach oben und setzt in der nächsten Spalte fort. Die Anzeigeoption „Boxen je Spalte“ erlaubt zwei bis sechs Zeilen, zunächst drei. Dieser reversible Startwert behauptet keine tatsächliche Stapelhöhe; die Listenansicht bleibt aufsteigend von oben nach unten. Keine Umnummerierung, Datenmigration oder Änderung gespeicherter Aufstellungen.

**Dokumentation:** Lageranleitung, Softwaredesign und Testanleitung aktualisiert. Das Schema bleibt unverändert; die Datenantwort ergänzt lediglich die vorhandene Katalogbild-URL.

**Verifikation:** Vollständige Suite **534 bestanden, 0 fehlgeschlagen, 0 übersprungen; 71,59 % Coverage**. Beide isolierten Playwright-Läufe bestanden, keine JavaScript-Fehler. Erweiterte Regression prüft Teilevorschau, tatsächliche Kartenkoordinaten von unten nach oben, nächsten Spaltenbeginn, wählbare Zeilenzahl und alternative Listenreihenfolge. Ruff, Formatprüfung der drei betroffenen Pythondateien, projektweites BasedPyright (0 Fehler/Warnungen), JavaScript-Syntax und Diff-Whitespace erfolgreich. Lokale Dokumentverweise geprüft. Entwicklungsserver neu gestartet; rein lesender Browserlauf mit der freigegebenen Sammlung bestätigt 18 Karten in Regal 11/Fach 1, Teilevorschauen, Spaltenrichtung und Mobilbreite. Externe Requests wurden in Browserprüfungen abgefangen; tatsächliche Verfügbarkeit externer Katalogbilder bleibt anbieterspezifisch und wird durch das Ersatzsymbol abgefangen.

## 2026-11-15 – Lagerort-Auswahllisten numerisch sortiert

**Ergebnis:** Alle vollständigen Lagerort-Auswahllisten verwenden jetzt dieselbe natürliche Sortierung wie die Fachauswahl: Bereich, Regalnummer und zugehörige Fachnummer. Damit sind insbesondere Kategorieziele und Strukturformulare nicht länger nach Anlagereihenfolge gemischt. Beschriftungen und gespeicherte IDs bleiben unverändert. Lageranleitung ergänzt; keine Schema- oder Architekturänderung.

**Prüfung:** JavaScript-Syntaxprüfung erfolgreich. Im laufenden Entwicklungsserver per Playwright alle vier vollständigen Auswahllisten mit jeweils 61 Orten geprüft: durchgehend numerisch sortiert, beispielsweise Regal 1 mit Fach 1 bis 6 vor Regal 2. Nur lesende Browseraktionen. Diff-Whitespace und lokale Dokumentverweise geprüft. Keine erneute vollständige Python-Testsuite für diese reine Sortierung der Anzeige ausgeführt.

## 2026-11-15 – Bestehende Lagerinhalte in der Regalübersicht sichtbar

**Ursache und Korrektur:** Die Übersicht zeigte ausschließlich bestätigte physische Einheiten. Obwohl alle bisherigen Lagerzeilen erhalten waren, wirkten die Fächer deshalb leer. Bestehende Boxbeschriftungen erscheinen jetzt als gestrichelte Beschriftungsgruppen mit anklickbaren Teilen, Farben, Notizen und ungeklärten Mengen. Fehlende oder mehrdeutige Adressen bleiben separat auffindbar. Numerische Sortierung, Suche und begrenzte Listen erhalten Originaletiketten und Nummernlücken. Eine bestehende Inhaltszeile kann über das reguläre Formular gezielt einem geprüften Behälter zugeordnet werden.

**Datenschutz und Platzplanung:** Rein lesende Projektion ohne neue Behälter, erfundene Mengen oder Schemaänderung. Unbestätigte Altbelegung verhindert positive Aussagen über freie Stellfläche und Passung. Die unveränderte Originalmigration behält ihre journalisierte Prüfsumme. Softwaredesign, Lageranleitung, Testanleitung und Abnahmenachweis aktualisiert; eine Änderung der Schemareferenz ist mangels Schemaänderung nicht erforderlich.

**Verifikation:** Fünf neue Regressionen zunächst fehlgeschlagen, danach bestanden. Abschließende vollständige Suite: **534 bestanden, 0 fehlgeschlagen, 0 übersprungen, 71,58 % Coverage**. Bestehender und neuer Playwright-Browserlauf auf isolierter Datenbank erfolgreich, einschließlich tatsächlicher Einzelzuordnung, Textsicherheit und Desktop-/Mobilansicht. Projektweites Ruff erfolgreich; Formatprüfung aller Pythondateien unter Anwendung/Tests erfolgreich (98 Dateien), BasedPyright ohne Fehler/Warnungen, JavaScript-Syntax und Diff-Whitespace geprüft. Der zusätzlich versuchte repositoryweite Formatter-Check meldet ausschließlich zwei unveränderte historische Markdown-Berichte mit alten Codebeispielen; diese wurden nicht umformatiert.

**Reale Entwicklungsansicht:** Server mit der freigegebenen gefüllten Sammlungsdatei neu gestartet. HTTP 200 für Health, Lagerseite und Datenantwort. Rein lesender Browserlauf zeigt bestehende Gruppen und deren Inhalte, ohne JavaScript-Fehler oder horizontales Überlaufen bei 390 Pixeln. Die 2.935 bestehenden Zeilen ergeben 1.269 Beschriftungsgruppen: 1.624 Zeilen eindeutig unter Fächern, 1.311 mit noch ungeklärtem Fundort. Keine physische Einheit automatisch erzeugt. Ursprüngliche Sammlungszeilenzahlen und Inhaltsfingerabdrücke anschließend erneut mit der Baseline verglichen und unverändert bestätigt. Ausnahme: Die bestehende Dashboard-Funktion hat einen zusätzlichen Tages-Snapshot für den 15. November mit 425 Sets angelegt; die beiden ursprünglichen Snapshots sind unverändert. Das Migrationsjournal blieb unverändert.

**Vor Ort offen:** Tatsächliche Behälteridentität, Aufstellung, Stapel, Mengen und Maße bleiben physisch zu bestätigen; vorhandene Beschriftungen allein belegen diese Eigenschaften nicht.

## 2026-11-15 – Gefüllte Sammlungsdatei nach Bestätigung aktiviert

**Auftrag und Ergebnis:** Nach ausdrücklicher Auswahl durch den Nutzer auf `data/instance/brick_manager.db` umgestellt, dieselbe Datei wie `/app/data/instance/brick_manager.db`. Lokalen `.env`-Override auf den absoluten Pfad gesetzt und den Entwicklungsserver auf `127.0.0.1:5000` neu gestartet. Der geöffnete Dateideskriptor des laufenden Prozesses bestätigt genau diese Datei.

**Sicherung und Migration:** Vorher konsistente SQLite-Sicherung `data/instance/backups/brick_manager-before-warehouse-20261115T124120657968Z.db` erstellt. Migration und Wiederholung auf isolierter Kopie sowie ORM-Lesezugriffe geprüft. Danach die freigegebene Datei migriert und erneut mit der Sicherung verglichen: ursprüngliche Datentabellen mit unveränderten Zeilenzahlen, sämtliche ursprünglichen Spalten der sammlungseigenen Tabellen mit identischen SHA-256-Fingerabdrücken. Der ursprüngliche Journaleintrag blieb unverändert; die neue Migration wurde zusätzlich journalisiert. Keine Wiederherstellung und kein Reset.

**Bestand und Laufzeit:** 425 eigene Sets, 53.820 Set-Teilzeilen und 2.935 Lagerzuordnungen erhalten. Alle 2.935 Altzuordnungen besitzen ein nachvollziehbares Migrationsmapping; neue physische Mengen bleiben unbekannt statt aus Setbeständen geschätzt zu werden. `/health`, `/warehouse` und `/warehouse/data` liefern HTTP 200. Die Datenantwort enthält alle 2.935 Lagerzuordnungen und 61 aus den vorhandenen Ortsbeschriftungen abgeleitete, noch ungeprüfte feste Orte.

**Vorhandene Datenlücken:** Die 127 bereits vor der Migration bestehenden Fremdschlüssel-Verweislücken blieben unverändert: 21 Minifigurenteil- und 18 Set-Teil-Verweise sowie 9 Lagerzuordnungen ohne passenden Katalogteil; außerdem 75 Inventarteil- und 4 Inventarfiguren-Verweise ohne zugeordnetes Inventar. Keine dieser Bestandszeilen wurde bereinigt oder gelöscht. Die vorherige kleinere Datenbankdatei bleibt unangetastet erhalten.

## 2026-11-15 – Gefüllte Sammlungsdatei und irrtümliche Dateizuordnung identifiziert

**Korrektur der Zuordnung:** Die Sammlung liegt in `data/instance/brick_manager.db`, identisch mit der unter `/app/data/instance/brick_manager.db` eingebundenen Datei. Read-only-Prüfung: 425 eigene Sets, 53.820 Set-Teilzeilen und 2.935 Lagerzuordnungen; außerdem 64.998 Katalogteile und 28.605 Katalogsets. Diese Datei ist etwa 196 MB groß und besitzt noch keine physische Lagermigration.

Die zuvor ausdrücklich benannte Datei `brick_manager/instance/brick_manager.db` ist eine andere Datei mit leeren Sammlungs-/Katalogtabellen. Auch deren vor dem Serverstart angelegte Sicherung und die benachbarte Kopie enthalten dort keine Bestandszeilen. Die frühere Leer-Aussage beschreibt diese andere Datei und nicht die gefüllte Sammlung; die Zuordnung hätte vor dem Umstellen umfassender geprüft werden müssen.

**Vorgehen:** Ausschließlich lesende Datenbankverbindungen mit `mode=ro` und `query_only`; weder Datenbankinhalte noch Konfiguration geändert. Den richtigen Zielpfad zur Klärung vorgelegt, bevor die gefüllte Sammlung migriert oder der Server umgestellt wird.

## 2026-11-15 – Originalmigration nach automatischer Umformatierung wiederhergestellt

**Ursache:** Die angewendete `20261115_physical_storage.py` hatte nach einer reinen Umformatierung eine neue Dateiprüfsumme. Der Python-AST war identisch; der Migrationsrunner lehnte die Datei korrekt ab. Der bisherige Ruff-Ausschluss galt bei expliziten Dateilisten der Pre-commit-Hooks nicht zuverlässig.

**Korrektur:** Die bytegenaue Originalfassung aus dem geprüften Wheel wiederhergestellt. Deren SHA-256 `4cfeaa1b620088e3e31bb1809f068f12fbde798dfa64b14f6da58d39e4d17d87` stimmt mit dem vorhandenen Datenbankjournal überein. Die formatierte Fassung für die Nachvollziehbarkeit unter `/tmp/brick-migration-formatted-before-recovery.py` aufbewahrt. Die bereits vorgemerkte Migration im Git-Index ebenfalls auf die Originalbytes synchronisiert. `force-exclude = true` und explizite Ausschlüsse der vier mutierenden Hooks verhindern erneutes Umschreiben; die beiden zugehörigen Konfigurationskorrekturen sind ebenfalls vorgemerkt. Andere vorgemerkte Änderungen bleiben erhalten.

**Prüfung und Grenzen:** Der Formatierungsfehler wurde mit dem echten Ruff-Aufruf reproduziert. Danach 18 gezielte Formatter-/Migrationsprüfungen bestanden; Hook-Konfiguration gültig. Die echte Datenbank nur lesend mit der wiederhergestellten Datei verglichen, das Journal nicht geändert und keinen Backfill erneut ausgeführt. Der bestehende Server liefert `/health` und `/warehouse` mit HTTP 200. Abschließender Gesamtlauf: **529 bestanden, 0 fehlgeschlagen, 0 übersprungen, 71,34 % Coverage**. Projektweites Ruff, Formatprüfung (99 Dateien), BasedPyright (0 Fehler/Warnungen), gültige Hook-Konfiguration sowie explizite Ruff-Aufrufe auf der wiederhergestellten Migration erfolgreich. Qualitätsreferenz aktualisiert; keine fachliche Schemaänderung erforderlich.

## 2026-11-15 – Lagerverwaltung auch ohne Umgebungsvariable aktiv

**Ergebnis:** Bestätigt, dass `Config.WAREHOUSE_ENABLED` bereits mit dem Fallback `true` arbeitet und die Route bei fehlendem Konfigurationsschlüssel ebenfalls aktiviert bleibt. Dokumentation und `.env.example` präzisieren den Standard ausdrücklich auch für eine fehlende Umgebungsvariable. Keine Laufzeitänderung nötig.

**Regression:** Die reale Konfiguration wird mit fehlender Variable und explizitem `true` geladen und jeweils über den regulären `/warehouse`-Einstieg geprüft. Verzeichniserzeugung dabei isoliert; vorhandene deaktivierte Konfiguration wird weiterhin vom bestehenden Test geprüft. Keine Bestandsdaten oder laufenden Servereinstellungen verändert. Verifikation: 26 Warehouse-Vertragstests bestanden; Ruff, Formatierung und Diff-Prüfung erfolgreich.

## 2026-11-15 – Entwicklungsserver auf ausdrücklich gewählte Datenbank umgestellt

**Auftrag und Ergebnis:** Auf Nutzerwunsch die vorhandene Datei `brick_manager/instance/brick_manager.db` verwendet. Der zuvor laufende Entwicklungsserver hatte aufgrund des relativen `.env`-Overrides die andere Datei `brick_manager/instance/data/instance/brick_manager.db` geöffnet. Den lokalen, nicht versionierten Override auf den absoluten gewünschten Pfad geändert, den bisherigen Projektserver regulär beendet und Flask auf `127.0.0.1:5000` mit genau dieser Datenbank neu gestartet.

**Sicherung und Prüfung:** Vorher konsistente SQLite-Sicherung unter `brick_manager/instance/backups/brick_manager-before-start-20261115T113301629290Z.db` angelegt. Migration an einer temporären Kopie geprüft, anschließend beim autorisierten Start angewendet. Die Zeilenzahlen aller 19 ursprünglichen Tabellen sind gegenüber der Sicherung unverändert; keine Fremdschlüsselverletzungen. Zwei Migrationsstände sind journalisiert. Die gewählte Datei enthält derzeit 0 eigene Sets und 0 Lagerzuordnungen.

**Laufzeitnachweis:** Offene Dateideskriptoren des neuen Flask-Prozesses zeigen die ausdrücklich gewählte Datei. `/health` und `/warehouse` antworten mit HTTP 200. Keine Anwendungscodeänderung, kein Deployment, Reset oder Restore; der Entwicklungsserver bleibt aktiv.

## 2026-11-15 – SQLite-Start mit verschachteltem Datenbankpfad korrigiert

**Fehler und Ursache:** Der reguläre Flask-Start brach beim Migrationsrunner mit `sqlite3.OperationalError: unable to open database file` ab, wenn der konfigurierte Datenbankpfad zusätzliche noch fehlende Unterverzeichnisse enthielt. Relative SQLite-Adressen werden von Flask-SQLAlchemy unter seinem Instance-Verzeichnis aufgelöst; das Anlegen des separat konfigurierten Instance-Ordners reicht dafür nicht.

**Korrektur:** Der Runner legt die Elternverzeichnisse genau der ausgewählten SQLite-Datei vor dem Öffnen an. Keine alternative Datenbank, kein Reset und keine Änderung bereits versionierter Migrationsartefakte. Read-only-Inspektion und Sicherungsquellen bleiben von der Verzeichniserzeugung getrennt. Die Entwicklungsanleitung erklärt Pfadauflösung und erneutes `.env`-Laden trotz `env -u`.

**Verifikation:** Fehler für relative/absolute verschachtelte Pfade und über den regulären Flask-CLI-Loader mit einer temporären Datenbank reproduziert. Nach Korrektur 13 fokussierte Migrations-/Starttests bestanden, einschließlich Wiederholung und Erhalt eines gespeicherten Eintrags. Ruff, Formatprüfung und BasedPyright für die Änderung erfolgreich. Abschließender Gesamtlauf: **521 bestanden, 0 fehlgeschlagen, 0 übersprungen, 71,34 % Coverage** (113,34 Sekunden). Kein Start gegen die vorhandene Bestandsdatenbank ausgeführt; vorhandene Projekt-/Abhängigkeitsänderungen beibehalten.

## 2026-11-15 – Lagerverwaltung vollständig implementiert und automatisiert abgenommen

**Ergebnis:** P0–P7 einschließlich eigener Planliste und P8-Automation umgesetzt: feste Orte, identifizierbare Behälter/Stapel, Mengen je Fundort, additive Migration, Altbestandsabgleich, Regalfront/Listenansicht, bestätigte Bewegungen, Stellflächen-/Höhenprüfung, Kataloghistorie sowie manuelle Archiv- und Aufnahmevorschläge. Der unbekannte Eigenbedarf trägt den abgestimmten Hinweis; bei Aufnahme bleibt das Kategorieregal Standard. Repräsentative Testfächer ersetzen die Voraussetzung eines echten Pilotfachs.

**Datenerhalt und Review:** Frische und alte Testdatenbanken, unveränderte Mengen/Beschriftungen, Migrationswiederholung und Rollback geprüft. Zusätzliche unabhängige Prüfungen führten zu Regressionstests für unbekannte Nachbarmaße, ganze Stapelhöhen, doppelte Zukunftsziele, lose Auflageflächen, unveränderte Stapelregeln, No-op-Platzwirkungen und belegte Magazinkinder. Unbekannte Altfarben können explizit aufgelöst werden. API-Authentifizierung bleibt der Legacy-Konfliktprüfung vorgelagert. Bestehende Änderungen an Sprachregel und Projektdateien beibehalten.

**Verifikation:** Abschließender vollständiger Python-Lauf **518 bestanden, 0 fehlgeschlagen, 0 übersprungen, 71,34 % Coverage**. Node-Navigation **8 bestanden** und Warehouse-Syntax geprüft; der bestehende Test-Harness wurde für mehrere unabhängige Eventlistener korrigiert. Echter Chromium-Durchlauf **8 Ablaufprüfungen, 0 JavaScript-Fehler** mit aktiver CSRF-Prüfung. Ruff, Formatprüfung, projektweites BasedPyright (0 Fehler/Warnungen), fokussiertes Bandit, Shell-Syntax, Source-/Wheel-Build sowie lokale Dokumentationsverweise und CRLF-bewusste Diff-Prüfung erfolgreich. Alle Prüfungen nutzten Entwicklungs-/Testumgebungen; keine Produktivdatenbank, Live-Synchronisation, Push oder Deployment.

**Dokumentation und Grenzen:** [Abnahmeprotokoll](plans/storage-acceptance.md) gleicht jedes Plankriterium ab; [Lageranleitung](guides/warehouse.md), Schema, Architektur, Softwaredesign, Konfiguration und Testanleitung beschreiben den Iststand. Reale Auswahl, Zählung und Vermessung eines Lagerfachs sowie Bestätigung von Auflage-, Last- und Zugriffseigenschaften bleiben Vor-Ort-Arbeit. Unbekannte Maße werden nicht als sichere Passung ausgegeben.

## 2026-11-15 – Bricks als verbindlicher Produktbegriff

**Ergebnis und Grund:** Nutzerwunsch zur Projektsprache in `AGENTS.md` und der [Terminologiereferenz](reference/terminology.md) festgehalten und im Index verlinkt. Eigene Texte verwenden Bricks; der Projektname bleibt Brick Manager. Bereits vorhandene Textänderungen in Anwendung, Projektkommentaren und Dokumentation beibehalten.

**Prüfung:** Repositoryweite Textsuche einschließlich versteckter Projektdateien durchgeführt. Verbliebene Treffer betreffen vorgeschriebene externe API-Pfade samt Tests, einen bestehenden technischen Dateiverweis und generierte Analyseauszüge. Diese werden nicht pauschal umbenannt. Lokale Links und `git diff --check` für die in diesem Auftrag geänderten Dokumentationsdateien geprüft. Keine Anwendungstests für die reine Dokumentationsänderung ausgeführt.

**Grenzen:** Keine fachliche Änderung oder Datenmigration; Original-Katalog- und Nutzerdaten bleiben erhalten. Technisch erforderliche Schreibweisen bleiben gültig. Die Sprachregel ist keine rechtliche Bewertung.

## 2026-11-15 – V1-Entscheidungen zur Archivprüfung bestätigt

**Ergebnis und Grund:** Nutzerentscheidung im [Lagerplan](plans/storage-archive-intake.md) und [Entscheidungsprotokoll](architecture/decisions.md) festgehalten: zuerst Behälter, Stapel und Mengen je Fundort einschließlich Migrations-/Schreibgrundlage. Bereits V1 zeigt alte, seltene Teile bei belastbarer Set-Anzahl und belastbarem letztem Set-Jahr trotz unbekanntem Eigenbedarf zur manuellen Archivprüfung mit „Eigenbedarf unbekannt · bitte prüfen“. Der Nutzer entscheidet über Archivierung; bei Aufnahme bleibt das Kategorieregal Standard, bis der Eigenbedarf geklärt ist. Eine eigene Planliste ist dafür keine Voraussetzung.

**Korrektur zum ursprünglichen Planeintrag:** Regal 1/Fach 5 war ausschließlich ein Dummy-Beispiel, kein festgelegtes reales Pilotfach. Der Nutzer bestimmt das Pilotfach später. Paketabhängigkeiten, UI-Regeln und Testmatrix wurden entsprechend präzisiert; der Index verweist auf den aktualisierten Plan. Die übrigen reversiblen Planungsannahmen bleiben offen.

**Prüfung und Grenzen:** Dokumentationsverweise und `git diff --check` geprüft. Nur Dokumentation geändert; keine Anwendungstests, Datenbankzugriffe oder Implementierung ausgeführt. Die Bestätigung dokumentiert Produktentscheidungen vor der Umsetzung.

## 2026-11-15 – Lager-, Archivierungs- und Einlagerungsplan

**Ergebnis und Grund:** Den [Implementierungsplan](plans/storage-archive-intake.md) für Lageransicht, Archivierung und Einlagerung anhand des Checkouts `845921b` erstellt. Er umfasst konkrete Code-Einstiegspunkte, Datenlücken, ein additives Zielmodell mit Migrations-/Kompatibilitätsstrategie, UI-Abläufe, regelbasierte historische Auswertung, sicheren Umgang mit unbekanntem Bedarf, Umsetzungspakete, Testmatrix und Pilot Regal 1/Fach 5. Annahmen und erst vor Ort mögliche Passprüfungen sind gekennzeichnet.

**Dokumentation:** Plan im Index sowie in High-Level- und Softwaredesign als unimplementierter Vorschlag verlinkt. Schema- und Ist-Referenzarchitektur bleiben inhaltlich unverändert, da kein neues Laufzeitverhalten implementiert wurde. Es wurden keine neuen Architekturentscheidungen als bereits angenommen eingetragen.

**Prüfung:** Modelle, betroffene Routen/Services, Import-/Migrationsablauf, UI-Einstiegspunkte und einschlägige Testdateien statisch gelesen. Lokale Markdown-Datei- und Abschnittsverweise der für diesen Auftrag geänderten Dokumente sowie `git diff --check` geprüft; der dokumentierte Git-Diff der Anwendungsdateien ist leer. Keine Anwendungstests, Serverstarts, Datenbankzugriffe, Migrationen oder externen Synchronisationen ausgeführt.

**Offene Grenzen:** Reale Datenqualität und Inhalt/Geometrie des Pilotfachs sind ungeprüft. Maße und Stapelaussagen aus dem Auftrag wurden nicht unabhängig verifiziert. Automatische Archivkandidaten erfordern künftig geprüfte Katalog-/Inhalts-/Bedarfsabdeckung. Die Phase endet mit dem Plan; Anwendungscode und Datenbank bleiben unverändert.

## 2026-11-15 – KI-Rollen und zentrale Dokumentationspflege

**Ergebnis und Grund:** Die vorhandenen vier Fach-Skills wurden durch Architektur-, UX- und Security-Skills sowie sieben projektbezogene Agenten ergänzt. Architektur, Entwicklung, Tests, Usability, Sicherheit, Datenbank und UX-Design haben eigene Zuständigkeiten. Die Einrichtung ist in der [KI-Anleitung](guides/ai-collaboration.md) beschrieben.

`docs/` ist als zentrale Projektablage verbindlich festgelegt. [High-Level-Design](architecture/high-level-design.md) und [Softwaredesign](architecture/software-design.md) ergänzen die vorhandene [Referenzarchitektur](architecture/reference-architecture.md). `AGENTS.md` und die Entwicklungs-/Architektur-Skills verlangen Dokumentationspflege im selben Change und einen integrierten Logbucheintrag. Der [Dokumentationsindex](README.md) ordnet Änderungen den passenden Dokumenten zu.

**Prüfung:** Alle sieben Skills wurden mit dem Skill-Validator erfolgreich geprüft. Die sieben Agentendateien wurden als TOML gelesen und ihre erforderlichen Felder und Skill-Verweise geprüft. Lokale Markdown-Verweise der betroffenen Dokumente und `git diff --check` wurden geprüft. Die neuen Designdokumente wurden anhand der Referenzarchitektur sowie der Teile-Lagerort-Route und Test-Fixtures abgeglichen. Es wurden keine Anwendungstests für diese Dokumentations-/Konfigurationsänderung ausgeführt.

**Offene Grenzen:** Die tatsächliche Agentenerkennung und Ausführung in einer neuen Codex-Client-Sitzung ist weiterhin ungeprüft. Diese Arbeit umfasst keinen vollständigen Architektur-, Usability- oder Sicherheitsaudit. Anwendungscode und persistierte Sammlungsdaten wurden nicht verändert.

## 2026-11-23 – Gemeinsamer Modellbestand und Bautechnik-Katalog

**Ergebnis und Grund:** Die [zentrale Quellenablage](guides/reference-library.md) wurde über den
benachbarten Creator erweitert: 691 zusätzliche OMR-Modelle und 65 PDFs, bei Erhalt der alten
Setordnernamen, Originaldownloads und abweichenden Revisionen. Der OMR-Wiederholungslauf kopierte
nichts und erkannte 1.180 vorhandene Dateien. Drei unvollständige/nicht lesbare Modelle bleiben
zurückgestellt. Zwei unterschiedliche Trophy-Anleitungen wurden als Nicht-Set-Referenzen abgelegt;
Etikettenexporte bleiben außerhalb der Setablage.

Die inkrementelle Analyse umfasst 1.182 Modelle mit 1.359.717 Teileplatzierungen und 118 beobachtete
Mustervorlagen. Der lokale HTML-Katalog und LDraw-Vorlagen liegen in `_creator/knowledge/`;
Quellen-/Regelhashes ermöglichen Wiederverwendung, separate Rückmeldungen erhalten verworfene
Ansätze als Gegenbeispiele. Der Wiederholungslauf nutzte alle 1.182 Caches. Der PDF-Index umfasst
11.766 Dateien in 7.101 Ordnern. Buch-/Varianten-Zuordnung, vollständige visuelle PDF-Auswertung,
physische Tragfähigkeit und automatische Freigabe neuer Generatorregeln sind damit nicht belegt.

Schlossfront V2 in 1:42, Stückliste, Bericht, Vorschau und Maßstabsdefinitionen sind unter
`_projects/burgfarrnbach/` gespeichert. Generierte Modelle werden nicht als Quellen erneut
eingelesen. Vier frühere Temp-Bilddateien fehlten und konnten nicht archiviert werden.

**Prüfung:** Der Creator bestand `./scripts/verify.ps1` mit Ruff, striktem mypy und 99 Tests.
Reale Dateiimporte wurden per SHA-256 geprüft; der OMR- und Analyse-Wiederholungslauf wurden
ausgeführt. Betroffene lokale Dokumentationslinks und Diff-Whitespace wurden geprüft. Keine
Brick-Manager-Anwendungstests ausgeführt, weil dessen Änderung auf Dokumentation sowie die
gemeinsam autorisierte Datei-/Katalogablage beschränkt ist.

**Abgrenzung:** Keine Sammlungsdatenbank geöffnet, kein App-Start, keine Migration oder
Bestandsänderung. Datenbankschema und Laufzeitarchitektur wurden nicht geändert und benötigen
deshalb keine Schema-/Architekturreferenzänderung. Die Anleitung beschreibt den verifizierten
Dateivertrag. Modellanzeige/-download im Manager, OneDrive-Synchronisierung, unabhängige Sicherung
und Wiederherstellung bleiben ungeprüft; fremde Arbeitskopieänderungen wurden erhalten.

## 2026-11-23 – Gemeinsame Bibliotheksidentitäten und erster Lernpilot

**Ergebnis:** Der [gemeinsame Dateivertrag](reference/shared-library.md) ergänzt die bestehende
Quellenablage um `_library/` mit beständiger Bibliothekskennung, Inhaltskennungen, Set-/Ausgabe-/
Variantenbeziehungen, kuratierten Quellenzuordnungen und versionierten Baugruppen. Bestehende
PDF-/Modellpfade und Importmanifeste bleiben erhalten. Die aktuelle Projektion umfasst 1.279
Inhalte, 7.666 Referenzsets, 1.178 Variantenlabels und 11.766 PDFs; 11.689 ältere PDFs haben noch
keinen Inhaltsfingerabdruck und sind als offen markiert. Referenzsets sind keine Sammlungsexemplare.

Der Creator-Pilot zu 5891 verbindet sechs gedruckte Schritte aus PDF 4584851 mit Modellschritten
und prüft deren Mengen sowie zwei Fenster-/Flügelinstanzen. Die versionierte Flügelbaugruppe wird
in einer Schloss-V3-Variante verwendet; eine weitere Variante verwendet einen passenden 4×5-
Einzelrahmen. Der Teilevergleich erfasst 296 Fenster-/Tür-/Scheibeneinträge, darunter 56 Fensterkörper,
und zeigt 43 passende 4×5-Kandidaten als native Ansichten. Quellen-Sichtzuordnung, Mengen-/Posen-
prüfung, technische Einbauregel und noch ausstehende physische Prüfung bleiben unterscheidbar.
Der bisherige Quellenkorpus wächst dadurch auf 120 beobachtete Vorlagen aus 150 Hypothesen.

**Architektur:** High-Level-Design, Referenzarchitektur, Softwaredesign und Entscheidungsregister
verweisen auf die Bibliotheksreferenz. Die [Anleitung](guides/reference-library.md) dokumentiert
Artefakte und den künftigen Verbraucheradapter. Der Manager bleibt heute beim bestehenden
PDF-/Bild-Dateiscan. Gemeinsamer Reader/API, weitere Downloadtypen, konkurrierende Schreiber und
eine spätere physische Quellenverschiebung sind Vorschläge; keine neuen Laufzeitkomponenten.

**Prüfung:** Creator-Qualitätslauf mit Ruff, striktem mypy und 120 Tests bestanden. Reale Quellen-
und Exporthashes, wiederholte Pilotveröffentlichung, Einbau in der gesamten Schlossfront, HTML-Verweise,
Schema-Kernfelder und lokale Markdown-Links geprüft. Keine Manager-Anwendungstests nötig für
die hier reine Dokumentations-/Dateivertragserweiterung; keine App-Initialisierung, Migration oder
produktive Datenbankoperation durchgeführt. Das SQL-Schema bleibt unverändert und erhielt deshalb
keine vorgetäuschte neue Tabellenreferenz. Fremde Arbeitskopieänderungen blieben erhalten.

**Grenzen:** Die Sichtzuordnung stammt vom Agenten; ein unabhängiges menschliches/Studio-Review
und ein Probebau stehen aus. Keine allgemeine PDF-Rekonstruktion, trainierten Gewichte, automatische
Bestands-/Teile-ID-Zusammenführung, vollständige Altdokument-Fingerprints oder Backup-/OneDrive-
Wiederherstellungsprüfung. Die Architekturperspektive wurde im Hauptlauf angewandt, ohne separaten
Review-Agenten.

## 2026-11-23 – Quellenbelegte Architekturdetails und vorgemerkte Teileauswahl

**Ergebnis:** Der Creator ergänzt ein modellbasiertes Detailzertifikat mit vier ursprünglichen
Quellinhalten, nativen Prototypen und getrennten Einbauregeln. Die neue Schloss-V4 enthält
Mauerwerksprofile, Fensterrahmungen/-bänke, Gesimse, kleine Konsolen, Eckbetonungen, Rillenfries
und glatte Firstabdeckung. Die geneigte Dachhaut bleibt die bisherige Konstruktion. Die erneute
Analyse erreicht 124 beobachtete Muster aus 154 Hypothesen bei unverändert 1.182 Originalmodellen.
Teileposen sind Quellenbelege; die architektonische Verwendung bleibt eine geprüfte Anpassung.
Die modellbasierte Baugruppe erfindet keine PDF-Zuordnung und hat im Index `pairing_id=null`.

Sieben V4-Dateien wurden additiv und hashgeprüft unter
`_projects/burgfarrnbach/generated/minifigure-v4-classical/` abgelegt. Alle 1.280 vorherigen
Manifestdatensätze blieben erhalten. Der gemeinsame Index zählt nun 1.286 unterschiedliche
Inhalte, weiterhin 7.666 Referenzsets, 1.178 Variantenlabels und 11.766 PDFs sowie eine Zuordnung
und zwei Baugruppen. Generierte Revisionen bleiben vom ursprünglichen Lernkorpus getrennt.

**Auswahlregeln:** Die gewünschten Teile-/Farbexistenzprüfungen und der optionale Ersatz seltener
Teile sind als künftiger Vertrag festgehalten. Marktseltenheit, Korpus-Häufigkeit, Katalogexistenz
und eigener Bestand bleiben getrennt. Der aktuelle Export kennzeichnet diese Prüfungen als offen;
es gibt noch keine Verfügbarkeitsabfrage oder Ersetzungs-UI. [Referenz](reference/shared-library.md)
und [Ablageanleitung](guides/reference-library.md) wurden angepasst. Datenbankschema und
Manager-Laufzeitarchitektur bleiben unverändert; deshalb ist keine neue Schemareferenz nötig.

**Prüfung:** Creator-Qualitätslauf mit Ruff, striktem mypy und 132 Tests bestanden. Reale V4 mit
18.880 Teilen, 1.134 Detailauflagerprüfungen und gültigen Körper-/Decken-/Dachprüfungen erzeugt;
46 unterschiedliche native Teilekennungen, sieben Archivhashes und acht Galerieziele geprüft.
Lokale Markdown-Dateiziele und die betroffenen Dokumente auf Whitespace geprüft. Der globale
Manager-Diff enthält bereits fachfremde Whitespace-Befunde; diese wurden erhalten. Für diese
Dokumentations-/Dateivertragserweiterung wurden keine Manager-App-Tests, App-Initialisierung,
Migration oder produktiven Datenbankoperationen ausgeführt. Keine Sammlungsbestände verändert.

**Grenzen:** Rechnerische Geometrie-/Kontaktprüfungen sind keine Studio-, Mesh- oder physische
Baufreigabe. Unbekannte Quellenrechte bleiben unbekannt. Keine trainierten Gewichte, allgemeine
PDF-Rekonstruktion oder OneDrive-Wiederherstellungsprüfung. Kein separater Review-Agent eingesetzt.

## 2026-11-23 – Fotoiteration mit Halbkreisfenstern und großen Sandsteinquadern

**Ergebnis:** Die neue Creator-V5 nutzt drei native 20309-Halbkreisfenster und 15254-Bögen mit
Quellposen aus 10270. Vier Jumper-Mittelnoppen tragen jedes Fenster; die Bögen besitzen eigene
Auflager. Größere glatte Flächen und native Nut-Steine ersetzen die kleinen Mauerwerksprägungen
am Sockel. Die Fugen sind maßstabsbedingt kräftig; untere Rundbogenfenster, Keilsteine, Verglasung
der Halbkreisfenster und genaue Ornamente bleiben offen. V4 bleibt separat erhalten.

Die versionierte Baugruppe liegt unter `_library/modules/lunette-4x2/v1.json`, ihre native
Probe unter `_library/analyses/lunettes/v1/`. Elf V5-Ausgaben einschließlich Mittelteil- und
Mauerwerksansichten sowie das unveränderte Nutzerfoto wurden zentral hashgeprüft abgelegt.
Der sichtbare Fotohinweis Dirk Walther bleibt erhalten; daraus wurde keine Nutzungslizenz abgeleitet.
Alle 1.287 vorherigen Manifestdatensätze blieben erhalten. Der Index umfasst nun 1.296 Inhalte
und drei Baugruppen; Sets, PDF-Zahl, Varianten und die bestehende PDF-/Modellzuordnung unverändert.
Der neue Einzelnachweis ist keine zusätzliche globale Suchhypothese oder trainierte KI.

**Prüfung:** Creator-Qualitätslauf mit Formatierung, Ruff, striktem mypy und 142 Tests bestanden.
Die reale V5 hat 18.946 Teile und besteht 1.776 Detailauflagerprüfungen sowie Körper-, Decken- und
Dachprüfungen. Halb-Noppenkontakte, fehlende Auflager und veränderte Quellenposen wurden gezielt
getestet. Native Ansichten visuell geprüft; Archivhashes, Teilekennungen und lokale Markdown-
Dateiziele geprüft. Die Bibliotheksreferenz dokumentiert die neue rein dateibasierte Baugruppe.
Kein SQL-Schema-/Manager-Laufzeitvertrag geändert; deshalb keine Schemareferenzänderung und keine
Manager-App-Initialisierung oder produktive Datenbankoperation. Fremde Änderungen blieben erhalten.

**Grenzen:** Raster-/Hohlraumproxies sind keine Mesh-, Studio- oder physische Baufreigabe.
Farb-/Marktverfügbarkeit und OneDrive-Wiederherstellung bleiben ungeprüft. Keine externe
Veröffentlichung und kein unabhängiger Review-Agent.

## 2026-11-23 – Vergleich geprägter Steinflächen

Auf Nutzerhinweis wurden native 1×2-/1×4-Steinstrukturteile und das V5-Nut-Prinzip als gleich
große Musterflächen gerendert. Acht Studienartefakte liegen hashgeprüft unter
`_projects/burgfarrnbach/studies/stone-textures-v1/`; Quellen und V5 bleiben erhalten. Die bestehenden
Inventarcaches enthalten 98283 in 39 und 15533 in acht Modellen. Das ist ein Ansatzpunkt für
gezielte Verbands-/Auflageranalyse, keine zusätzliche bestätigte Baugruppenregel oder Marktprüfung.
Die drei Muster bestehen die vorhandenen Raster-/Kontaktprüfungen. Keine Änderung an
Anwendungscode, Datenbankschema oder produktiven Beständen; kein zusätzlicher App-Testlauf nötig.
Lokale Dokumentationsverweise und Whitespace geprüft. Physische Prüfung bleibt ausstehend.

## 2026-11-23 – Generische Baugruppen und unabhängige Transferbeispiele

**Ergebnis:** Der Creator trennt Quellenbelege, parametrisierbare Baugeometrie und Gebäudeanordnung.
Fensterrahmungen, Gesimse, Pfeiler, Friese, Mauerwerk und Halbkreisfenster sind aus der Schloss-
Geometrie herausgelöst. Ein zusätzliches Seitennoppen-/Tile-Panel setzt den Nutzerhinweis mit
11211-Ankern und 2431-/3069b-Tiles um. Der gemeinsame Katalog unter
`_library/assemblies/architectural-v1.json` enthält sieben begrenzte Rezepte, Parameter, native
Prototypen, Platzbedarf, Kontakte und getrennte Nachweis-/Prüfzustände. `assembly_stores` verlinkt
ihn im vorhandenen Index. Er wird nicht als ausführbarer JSON-Code behandelt.

Eine frei entworfene 40-Noppen-Fassade mit unterschiedlich großen Fenstern nutzt die gleiche
Modulschicht wie das Schloss. Sie hat 1.182 Teile und 282 explizite Auflagerprüfungen. Das native
Tile-Panel hat 92 Teile mit 27 seitlich befestigten Tiles. Vierzehn Ausgaben/Referenzdateien liegen
hashgeprüft unter `_projects/module-transfer/`; alle 1.307 vorherigen Manifestdatensätze blieben
erhalten. Der gemeinsame Index umfasst nun 1.318 Inhalte; der ursprüngliche Lernkorpus bleibt
bei 1.182 Modellen und 124 Mustern aus 154 Hypothesen. Originale, abgeleitete Baugruppen und
Projektbeispiele behalten unterschiedliche Rollen. Das Foto wird nicht zu einem Rechte- oder
Nachweisbeleg für die verdeckte Originalkonstruktion gemacht.

**Prüfung:** Creator-Qualitätslauf mit Formatierung, Ruff, striktem mypy und 169 Tests bestanden.
Tests prüfen unter anderem fremde Fassadenabmessungen, Vierfach-Drehungen, Halb-Noppenkontakte,
exakte native Tile-Posen, fehlende/falsche Seitenbefestigungen, Einbaufreiraum und unveränderliche
Kataloge. Zeilenenden-normalisierte Implementierungshashes erlauben Windows-/Container-Checkouts.
Die Schloss-V4-/V5-Modellgeometrie bleibt im Bytevergleich erhalten. Neue native Ansichten,
Archivhashes, 36 Teilekennungen und lokale Markdown-Dateiziele geprüft. Referenz, Ablageanleitung
und Logbuch aktualisiert; betroffene Dokumente ohne Whitespace-Fehler.

**Grenzen:** Keine automatische Kirchen-/Gebäudeerkennung aus Fotos, keine generelle SNOT-/Mesh-
oder physische Baufreigabe und keine Farb-/Marktprüfung. Quellenreplay für das konstruierte
Seitennoppen-Panel steht aus. Manager-App, Sammlungsschema und Laufzeitarchitektur unverändert;
deshalb keine neue Schemareferenz und keine Manager-App-Tests oder produktiven DB-Operationen.
Kein separater Review-Agent oder externe Veröffentlichung; fremde Änderungen blieben erhalten.

## 2026-11-23 – Einreihige Wände und gezielte Modular-Auswertung

**Ergebnis und Grund:** Der Creator setzt die Nutzerregel einer Noppe starker Tragwände um.
Lokale native Einbauten, Sockel und Auflager sind dokumentierte Ausnahmen. Das Seitennoppen-Panel
verwendet versetzte Körper-/Tile-Fugen und echte äußere Seitenkontakte ohne zweite Tragwand
(68 statt 92 Teile). Die Schloss-V6 hat 12.303 Teile mit überlappenden Deckenträgern auf einreihigem
Rückgrat; ältere Revisionen bleiben archiviert. Der aktuelle gemeinsame Rezeptkatalog ist
`_library/assemblies/architectural-v2.json`; V1 und Quellenzertifikate bleiben erhalten.

Die gezielte Nutzerliste enthält 14 vorhandene Originalmodelle mit 44.170 aufgelösten
Quellplatzierungen und 39 PDF-Dokumente mit 5.646 Seiten Triage. Native Seiten-Tile-Kontakte:
68 Beobachtungen, davon 26 mit unbesetzten Aufnahmen; 10251 belegt einen 1×4-Tile-Fall mit
Kontakten nur an den beiden Enden. Das ist keine physische Freigabe einer kompletten Wand.
19 Cover und zwölf Bauseiten wurden durch den Agenten gesichtet, weitere Seiten nur automatisch
triagiert. CFF-Schriften begrenzen Texthinweise; keine vollständige PDF-/3D-Rekonstruktion,
keine neue exakte Buch-/Modellschrittpaarung, kein KI-Training und keine automatische Regelfreigabe.
Die Berichte liegen unter `_library/analyses/modular-buildings/v1/`, erreichbar über `research_stores`.

30 Dateien wurden additiv und hashgeprüft zentral abgelegt: generierte V2-/V6-Ausgaben und die
unveränderten Nutzerreferenzen für Wand und Stationsdach. Alle 1.321 vorherigen Manifesteinträge
bleiben erhalten; nun 1.351 Einträge und 1.346 Inhaltsidentitäten. Der ursprüngliche Modellkorpus
bleibt bei 1.182 Quellen / 124 Mustern aus 154 Hypothesen; Set-/Varianten-/PDF-/Paarungs-/Quellenmodulzahlen
bleiben unverändert. Die Dachfotos und Anleitungsstichproben dienen als Vorschlag für abnehmbare
Dachschalen mit sparsamen Rippen; ein neues Walmdachmodul wurde noch nicht implementiert.

**Prüfung:** Creator `./scripts/verify.ps1`: Formatierung, Ruff, striktes mypy (45 Module),
178 Tests bestanden (60,39 Sekunden; 78 % Gesamt-Coverage). Reale CLI-Ausgaben, frische
Katalog-/Quellbelegprüfung, native Teilekennungen, Archivhashes, Erhalt aller alten Manifestdaten,
Berichtslinks und zwölf Bauseitenbilder geprüft. Native Wandansichten vorne/hinten/oben und
Fassadenansichten gesichtet; kein Studio-/physischer Belastungsnachweis. Lokale Markdown-Dateiziele
in 17 betroffenen Dokumenten geprüft. Referenz, Ablageanleitung und beide Projektlogbücher gepflegt.

**Grenzen:** Ausschließlich gemeinsame Dateien und Creator-Code; Manager-Laufzeit, Routen und
Sammlungsschema unverändert. Daher keine neue SQL-Schemareferenz und keine Manager-App-Tests.
Keine produktive DB-Operation, App-Initialisierung, Quellverschiebung, neue Abhängigkeit,
separater Agent oder Veröffentlichung. Farb-/Teileverfügbarkeit, physischer Probebau und
OneDrive-Synchronisations-/Wiederherstellungsprüfung bleiben offen.

## 2026-11-23 – Referenzen für gebogene Holz-Doppeltüren

Vier Nutzerbilder und die vorgeschlagenen Teile 2554/24054/6105 als wiederverwendbare Kandidaten
für Holzportale dokumentiert. Native Formen gerendert und gesichtet; 24054 ist der erste visuelle
Kandidat. Nennbreite eines Flügels, Scharnierabstand und lichte Öffnung bleiben getrennt. Die
unterschiedliche 6105-Höhenbezeichnung bei Nutzerlink und installiertem LDraw bleibt vermerkt.
Keine ungeprüfte Ersetzung des vorhandenen Schlossportals oder neue Generatorfreigabe.

Die offizielle 24054-Datei und ihr Unterteil mit ursprünglicher Attribution/Lizenz/Hash ergänzt,
ohne Studio-Installation zu ändern. Vier ursprüngliche Modelle frisch gehasht und geparst:
2554 in 6034/6285, größere 2400-Beispiele in 6059/10197. Kontakt-/Bogen-/Bewegungsprüfung und
Farbverfügbarkeit stehen noch aus. Rebrickable-Seiten waren nicht abrufbar; gelieferte Setzahlen
wurden nicht verifiziert. Kein KI-Training oder zusätzlicher Quellenmodul-Nachweis.

Zwölf Dateien additiv archiviert und hashgeprüft, alle 1.351 vorherigen Manifesteinträge erhalten;
jetzt 1.363 Einträge und 1.358 Inhaltsidentitäten. Studie unter
`_library/analyses/door-selection/v1/`, Bilder unter `_projects/door-references/wooden-double-door/`.
Die Ablageanleitung und Creator-Fachdokumentation verlinken den Forschungsstand. Manager-Code,
Routen und Sammlungsschema unverändert; daher keine neue Schemareferenz oder Manager-App-Tests.
Keine Produktionsdatenbankoperation, App-Initialisierung oder Quellenverschiebung.

**Prüfung:** Creator-Qualitätslauf mit Formatierung, Ruff, striktem mypy und 178 Tests bestanden
(119,37 Sekunden; 78 % Gesamt-Coverage). Keine neue Laufzeitfunktion oder neue Tests für diese
Referenzstudie. Der exportierte Wandausschnitt erhält exakt 26 Originalposen; Archivhashes,
Definitionshashes und Vorschaupfade sind geprüft. Lokale Dateilinks und Whitespace in sieben
betroffenen Markdown-Dokumenten sowie betroffene Git-Diffs geprüft. Physische Freigabe bleibt offen.

## 2026-11-23 – Wiederverwendbares 24054-Portal und Schloss V7

**Ergebnis:** Creator-Baugruppe `timber-double-portal:v1` mit zwei nativen Türflügeln,
vier explizit geprüften Clip-Eltern, Halbnoppenauflager, gestuftem 6108-Bogen und einer Noppe
tiefen Pfeilern umgesetzt. 37 Rezeptteile, 39 im unabhängigen Testaufbau einschließlich Boden.
Die optionale Schloss-V7 hat 12.319 Teile. Nachbarfenster sind symmetrisch um eine Noppe nach
außen versetzt; die obere Fensterbank teilt sich den Portalsturz. Bestehende V6 bleibt Standard.
Die Baugruppe ist ein konstruierter Adapter mit statischen Anschluss-/Auflagernachweisen,
ohne physische oder vollständige Bewegungsfreigabe. Öffnungsbilder sind gekennzeichnete Posen.

Die beiden gepinnten Türdefinitionen werden mit ursprünglicher Attribution/Lizenz in MPD-Dateien
eingebettet. Stücklisten zählen native Teile statt eingebetteter Primitive. Studio wurde nicht
verändert. Katalog V3 hat acht Rezepte; alte V1/V2 und die drei Quellenzertifikate bleiben erhalten.
24 Dateien additiv hashgeprüft archiviert; alle 1.363 früheren Manifesteinträge erhalten, jetzt
1.387 Einträge / 1.378 Inhaltsidentitäten. Gemeinsame Referenz und Ablageanleitung sind aktualisiert.

**Prüfung:** Creator `./scripts/verify.ps1` mit Formatierung, Ruff, striktem mypy (47 Module)
und 195 Tests bestanden (66,27 Sekunden; 77 % Gesamt-Coverage). 17 neue Tests prüfen native
Pivots, vier Einbaurichtungen, gestufte Auflager, Fehlerfälle, eingebettete Geometrie/Inventar
und die einreihige Schlossintegration. Reale CLI-Ausgaben und native Ansichten gesichtet.
Vorherige sieben Rezept-Prototypen sind unverändert; die Standard-V6 wird bytegleich erzeugt.
Archivhashes und Erhalt der bisherigen Manifestdaten geprüft. Keine unabhängige Review-Agentur
oder physische Baufreigabe. Bewegungsfreiheit, Cliphalt, genaue Laibung und Farbverfügbarkeit offen.

**Weitere Planung:** Der Creator dokumentiert den gewünschten Mehrfoto-Ablauf als Vorschlag mit
editierbarer Gebäudeabsicht zwischen Wahrnehmung und Bauplanung. Kein automatischer Upload,
Bild-KI-Dienst, Training oder neuer Container wurde eingerichtet. Manager-Code, Routen und
Sammlungsschema bleiben unverändert; deshalb keine SQL-Referenzänderung oder Manager-App-Tests.
Keine Produktionsdatenbankoperation, App-Initialisierung, Quellverschiebung oder Veröffentlichung.

Abschließend lokale Markdown-Dateiziele und Whitespace in fünfzehn betroffenen Dokumenten,
betroffene Git-Diffs, frisches Laden von Katalog V3, 24 Archivhashes und beide MPD-/LDR-
Wurzelinventare geprüft. Der gemeinsame Katalog ist eine lokale Dateiablage, keine externe Veröffentlichung.

## 2026-11-23 – Lokaler Foto-Fassaden-Editor im Creator

Der Creator ergänzt den bestätigten Projektablauf mit lokalen Originalfotos/PDF-Referenzen,
Informationen, Maßen, Maßstab/Farben, manuellen Öffnungsmarkierungen und geprüften nativen
Fassadenexporten. Private Nutzerdateien und alle daraus erzeugten Testartefakte bleiben auf
ausdrücklichen Wunsch außerhalb beider Git-Repositories und außerhalb des OneDrive-Arbeitsordners
in lokalen Anwendungsdaten. Lokale Git-Ausschlüsse sind zusätzlich gesetzt; keine dieser Daten
ist vorgemerkt, versioniert oder in die zentrale Quellen-/Trainingsbibliothek übernommen.

**Verifikation:** Creator-Qualitätslauf mit Formatierung, Ruff, strengem mypy (51 Module) und
218 Tests bestanden (67,51 Sekunden, 78 % Coverage). Reale lokale Qt-Markierung und
Hintergrunderzeugung, CLI-Export, Wiederöffnen, Hashes und Vorschau geprüft. Die native
Stückliste des privaten ersten Fassadentests stimmt mit dem Modell überein. Git-Ausschlüsse
und leere Staging-Bereiche beider Repositories geprüft. Keine unabhängigen Agenten eingesetzt.

Manager-Code, Routen, Schema und zentrale Quellenmanifeste bleiben unverändert. Deshalb sind
keine SQL-Referenzänderungen oder Manager-App-Tests erforderlich. Die ausführliche Anleitung,
Komponentengrenzen, ADR und geprüften Grenzen stehen in den Creator-Dokumenten. Der Ablauf
bleibt eine manuell markierte einzelne Rechteckfassade; automatische Bildanalyse, Dach und
Mehransichten-Fusion sind weitere Schritte. Keine Produktionsdatenbankoperation, App-Initialisierung,
Quellverschiebung, externe Übertragung oder Veröffentlichung.

## 2026-11-23 – Vollständiger privater Haus-Außenkörper im Creator

Der Creator ergänzt vier manuell kalibrierte Fassaden, einreihige Giebel-/Garagenwände,
native Fenster-/Türkombinationen, überlappende Decken, gestufte Platten-/Fliesendächer,
Garage und optionales Eingangsvordach/PV-Darstellung. Ein lokaler Gebäudeplan und unveränderliche
Exportrevisionen halten Maße, Quellenbezüge und Annahmen getrennt vom generischen Code.
Der Editor kann das Gesamtgebäude im Hintergrund erzeugen und zwei Ansichten anzeigen;
`building-build` bietet denselben Export als CLI. Der gemeinsame V3-Katalog bleibt unverändert.

**Prüfung:** Creator-Qualitätslauf mit Formatierung, Ruff, strengem mypy (58 Module) und 236 Tests
bestanden (73,01 Sekunden, 79 % Coverage); ergänzte Richtungsassertionen anschließend im
fokussierten Gebäudelauf geprüft (16 Tests). Reale CLI-/Desktop-Erzeugung, Ansichtswechsel,
native Teile-IDs, Modell/Stückliste, Quell- und Exporthashes sowie lokale Git-Ausschlüsse geprüft.
Wände und Modellstützen bleiben eine Noppe stark; Dach-/Deckenauflager sind lokale Ausnahmen.
Die Darstellung ist schematisch; Dachhaut, PV, Tor und Vordachstützen sind erste Näherungen.
Studio-/Probebau, Farbbeschaffbarkeit und genaue Innenräume sind noch offen.

Alle privaten Pläne, Fotos, Maße und Testausgaben verbleiben außerhalb der Repositories und
OneDrive in lokalen Anwendungsdaten. Keine Aufnahme in Git, zentrale Quellenmanifeste oder
Trainingsbestände, keine externe Übertragung. Ausschließlich synthetische Daten liegen in den
Code-Tests. Keine Produktionsdatenbankoperation oder Manager-App-Initialisierung. Manager-Code,
Routen und Schema bleiben unverändert; außer diesem Logeintrag sind keine Manager-Referenz-
oder SQL-Änderungen erforderlich. Verträge und neue ADR stehen in der Creator-Dokumentation.
Keine unabhängigen Agenten, Veröffentlichung, Migration oder Bereitstellung.

## 2026-11-24 — Lokale Wand-Wissensbasis im Creator

Der Creator ergänzt vier Wandfamilien mit getrennten Quellenbelegen, Einsatzregeln und
lokalem Feedback. Glatte Brick-Wände und Mauerwerkrelief sind im Gebäudegenerator nutzbar;
zwei weitere Oberflächen warten auf ihre Einbauadapter. Die neue Wandaufteilung verwendet
normale Bricks über lokal verfügbare Höhen statt durchgehender Plattenbänder. Abnehmbare
Geschosse mit eigenen Decken und lösbaren Übergängen sind als verbindliche Schnittstelle
dokumentiert, im Hausgenerator aber noch nicht umgesetzt.

Neue Kataloge, Prototypen und Rückmeldungen liegen ausschließlich in lokalen Anwendungsdaten
außerhalb Git und OneDrive. Private Hausdateien bleiben dort; keine Projektmaße oder Fotos
wurden in Quellenbestände, Tests oder gemeinsame Wissensbelege übernommen. Der bestehende
Quellenkatalog wurde gelesen und ausgewählte Belege erneut gehasht; kein neuer vollständiger
PDF-/Modellscan und keine Änderung zentraler Bibliotheksindizes erfolgte.

Tatsächliche Prüfung im Creator: Ruff, striktes mypy für 60 Module und 246 Tests bestanden
(78,41 Sekunden, 79 % Coverage); reale lokale Katalogveröffentlichung und Modellgenerierung
im Editor mit beiden Außenansichten erfolgreich. Verträge, Grenzen und Architekturentscheidung
stehen in der Creator-Dokumentation. Manager-Code, UI, Schema und Produktionsdatenbank wurden
nicht verändert oder initialisiert; deshalb sind hier keine weiteren Referenz-/Schemaänderungen
oder Manager-App-Tests erforderlich. Keine unabhängigen Agenten, Commits oder Übertragung.
Ein zusätzlicher Dokumentationscheck über Poetry erreichte sein Prüfskript nicht: Poetry
erkannte die vorhandene virtuelle Umgebung als defekt und scheiterte beim automatischen
Neuanlegen an einem Zugriffsfehler. Es erfolgte keine weitere Umgebungsreparatur; die
Dokumentation und das leere Staging wurden anschließend direkt mit PowerShell geprüft.
# 29. November 2026 – LDraw-Listenabruf

Das bestehende externe Skript `Downloads/download_ldraw_omr.py` stellt die OMR-Liste auf
100 Ergebnisse und verwendet die zugängliche Beschriftung der Seitentasten. Es prüft
Seitenbereiche, Zeilenzahl und eindeutige Gesamtzahl, damit ein unvollständiger Abruf
als Fehler endet. Ein lesender Live-Test erfasste 1.479 unterschiedliche Set-Links;
Modelldownloads wurden dabei nicht ausgeführt. Eine Referenzänderung ist nicht nötig,
da das eigenständige Skript außerhalb des Repositorys liegt. Die zweite ältere
Skriptversion blieb unverändert.

## 2026-12-01 – Originalverpackte Sets ohne falsche Fehlteile

Der gemeldete Fall Box 389 wurde mit isolierten Testdaten nachgestellt:
Status `sealed`, aber alte Einzelzählungen auf 0. Die Fehlteilansicht wertete
bisher ausschließlich diese Mengen aus. Originalverpackte Kopien werden nun
in HTML, den bisherigen Fehlteil-JSON-Lesewegen und den lokalen Lesewegen des
Rebrickable-Abgleichs ausgeschlossen. Setpflege, Bestandsfilter, Detailfortschritt
und Dashboard berücksichtigen vollständigen Besitz. Die Detailseite erklärt
die erhaltenen Einzelzählungen und aktualisiert die Darstellung nach dem Speichern.
Andere Statuswerte behalten ihre bisherige Mengenlogik. Beim Öffnen oder
Statuswechsel werden Zählmengen nicht automatisch überschrieben.

Verifiziert: zunächst 11 fehlschlagende Regressionen am alten Code; anschließend
858 pytest-Tests erfolgreich, 1 Windows-Symlinktest wegen fehlender Berechtigung
übersprungen, 23 Ressourcenwarnungen aus SQLite-Testverbindungen. Gesamtabdeckung
78,71 %. Dazu 30 JavaScript-Tests, neuer Browserablauf für Box 389 bei 1440/390
Pixeln sowie der bestehende Setdetail-Browserlauf einschließlich Speichern,
Rückkehr, Mengen-Tab-Navigation und Wiederholung nach Fehler erfolgreich.
Ruff und BasedPyright ohne Befund; lokale Markdown-Ziele der betroffenen
Dokumente geprüft. [Benutzeranleitung](guides/user-guide.md),
[Softwaredesign](architecture/software-design.md) und [Testanleitung](guides/testing.md)
beschreiben die Regel und ihre Nachweise.

Keine Migration, kein Zugriff auf die Produktivdatenbank, kein Live-Abgleich
und kein Neustart des Servers. Bereits bestehende Remote-Fehlteile und historische
Dashboard-Snapshots werden nicht rückwirkend geändert. Ein laufender Server benötigt die aktualisierte Codeversion.


## 2026-12-01 – Fehlteilkorrektur auf main integriert

Die Korrektur für originalverpackte Sets wurde auf ausdrücklichen Nutzerwunsch
über [PR #30](https://github.com/Kornhaas/Brick_Manager/pull/30) auf `main`
integriert (Commit `58062a33b0682ff8ae7037ff25dcb11a23de9072`). Der Pre-Push-Lauf
bestand mit 858 Tests und einem Windows-Symlink-Skip. Pflichtprüfungen, separate
Linux-Tests und Snyk waren vor dem Merge erfolgreich.

Der [Docker-Workflow auf main](https://github.com/Kornhaas/Brick_Manager/actions/runs/46648555035)
ist mit allen vier Jobs erfolgreich abgeschlossen: Tests, Image-Build/Push,
Container-Sicherheitsprüfung und abschließender Benachrichtigung. Der Container-
Gesundheitstest meldete `healthy` und `database: connected`. Die separaten
main-Workflows für Python-Tests, Lint und Codacy sind ebenfalls erfolgreich.
Das lokale main ist abgeglichen; unabhängige Dokumentationsänderungen wurden
vorher gesichert und bleiben erhalten. Keine Produktivdatenbank geöffnet,
keine Migration und kein Neustart des tatsächlichen Servers ausgeführt.
Eine weitere Designänderung ist für den reinen Integrationsschritt nicht nötig.


## 2026-12-01 – Direkter Wechsel zwischen Kategorie und Farbe

Die bisher im Dropdown versteckte Farbgruppierung ist in den Fehlteilen nun
zusätzlich über sichtbare Kategorie-/Farbe-Links direkt über der Liste erreichbar.
Die aktive Auswahl ist markiert, weitere Optionen bleiben im Dropdown
„Gruppierung“. Filter werden übernommen, die Ergebnisse beginnen beim Wechsel
auf Seite 1. Mit JavaScript gilt auch der aktuelle Filterentwurf; native Links
funktionieren ohne JavaScript mit den angewandten Filtern. Der bestehende Schutz
vor Navigation bei unbestätigten Mengen wird weiter genutzt. Ein dabei gefundener
Fehler wurde korrigiert: Das Zurücksetzen einer ungültigen Eingabe auf ihre
bestätigte Menge gibt die Navigation wieder frei, ohne erneut schreiben zu müssen.

Verifiziert: zunächst zwei fehlschlagende Link-Regressionen und ein roter
JavaScript-Fall zur Wiederfreigabe; anschließend 152 fokussierte pytest-Tests
und 30 JavaScript-Tests erfolgreich. Browserprüfungen bei 1440/390 Pixeln
bestanden einschließlich Kategorie-/Farbe-Wechsel, Filterentwurf, Tastatur,
Neuladen/Zurück, laufender Speicherung, 503/Wiederholung, ungültiger Menge und
Korrektur. Native Gruppierungslinks zusätzlich ohne JavaScript geprüft.
Ruff und BasedPyright ohne Befund. Benutzeranleitung, Softwaredesign und
Testanleitung wurden aktualisiert; lokale Markdown-Ziele geprüft.
Keine Migration, kein Zugriff auf die Produktivdatenbank und kein Live-Abgleich.
Die Änderung ist auf Nutzerwunsch für den Merge auf main vorgesehen.


## 2026-12-01 – Gruppierungsumschalter auf main integriert

Der direkte Kategorie-/Farbe-Wechsel ist auf ausdrücklichen Nutzerwunsch über
[PR #31](https://github.com/Kornhaas/Brick_Manager/pull/31) auf `main` integriert
(Commit `7ad7b1097e065cfe5ff810f1c2b4fc43f8054832`). Der Pre-Push-Lauf bestand
mit 862 Tests, einem Windows-Symlink-Skip und 78,74 % Gesamtabdeckung. GitHub-
Pflichtprüfungen, separate Linux-Tests und Snyk waren vor dem Merge erfolgreich.

Der [Docker-Workflow auf main](https://github.com/Kornhaas/Brick_Manager/actions/runs/46727293829)
endete mit vier erfolgreichen Jobs: Tests, Build/Push mit Containerprüfung,
Sicherheitsprüfung und abschließender Benachrichtigung. Auch die separaten
main-Prüfungen für Python-Tests, Lint und Codacy waren erfolgreich. Das lokale
main ist abgeglichen; unabhängige Dokumentationsänderungen wurden gesichert
und unverändert erhalten. Keine Produktivdatenbank geöffnet und kein Neustart
des tatsächlichen Servers ausgeführt. Eine weitere Designänderung ist für den
Integrationsschritt nicht erforderlich.
# 2026-12-02 – MyBricks4U-Downloader (experimentell)

Ein eigenständiges Downloadskript und seine Bedienung in der [Quellenablage](guides/reference-library.md)
wurden ergänzt. Die Sitemap und robots.txt wurden exemplarisch abgerufen; ein vollständiger
Download und automatisierte Prüfungen stehen aus. Poetry konnte wegen einer defekten lokalen
virtuellen Umgebung und verweigertem Zugriff nicht ausgeführt werden. Wiederaufnahme nach
unterbrochenem Dateischreiben ist noch nicht abgesichert. Keine Datenbankänderung.

## 2026-12-10 – Modellfortschritt und Lagerplatz der Setbox

Die Vollständigkeit zählt jetzt nur zum Bauen benötigte Modellteile, einschließlich
nicht als Ersatz markierter Minifigurenteile. Ersatzteile erhalten in Setliste und
Setdetail einen getrennten kleineren Fortschritt; ohne erfasste Ersatzteile wird
kein Prozentwert behauptet. Bestandsfilter, Teilesortierung und Dashboard-Prozent
verwenden dieselbe Modellteildefinition. Allgemeine Gesamtmengen und historische
Mengen-Snapshots bleiben einschließlich Ersatzteilen erhalten. Originalverpackt
behält seine Vollständigkeitsgarantie; gespeicherte Einzelmengen werden nicht
aufgefüllt. Fehlteilpositionen tragen sichtbare Modellteil-/Ersatzteil-Kennzeichen;
die Zusammenfassung trennt fehlende Mengen und erklärt eine reine Ersatzteilauswahl.

Setkopien bekommen außerdem `storage_location` als optionalen, frei benennbaren
Turm/Lagerplatz. Die Detailseite speichert maximal 120 Zeichen in einer Zeile
atomar mit den übrigen validierten Feldern und bleibt geöffnet. Der Platz steht
bei der Boxnummer in der Setliste, ist dort suchbar und erscheint bei der Setbox
in den Fehlteilen. Diese Ortsangabe verändert weder Boxnummern noch die Fundorte
loser Teile oder bestätigte Warehouse-Bewegungen. Die neue Vorwärtsmigration
`20261210_set_storage_location.py` ergänzt nur eine nullable Textspalte; alte
Migrationsartefakte wurden nicht verändert.

Verifikation: sieben neue Modellfortschritt-Fälle und neun Lagerplatzfälle am
alten Code rot nachgewiesen; insgesamt 20 neue Regressionen für beide Mengenmodelle,
Filter, Leer-/Originalverpackt-Fälle, Mengenänderungen, Escaping und atomare
Validierungsfehler sowie Migration eines alten Schemas, Wiederholung, SQLAlchemy-
Schreib-/Lesezugriff, Fremdschlüssel und Wiederherstellung aus einem SQLite-Backup.
Vollständiger Lauf: 882 bestanden, 1 Windows-Symlink-Skip, 78,87 % Gesamtabdeckung.
30 JavaScript-Tests sowie neuer Browserablauf bei 1440/390 Pixeln erfolgreich.
Bestehende Detail-, Originalverpackt- und Fehlteilfilter-Browserläufe ebenfalls
erfolgreich, einschließlich Rückkehr, Tab, Speicherfehler/Wiederholung und
JavaScript-freiem Gruppierungswechsel. Ruff, Formatprüfung, BasedPyright und
lokale Markdown-Links geprüft. Nach explizitem Schließen der neuen SQLite-
Testverbindungen wurden die 20 neuen Tests nochmals erfolgreich ausgeführt.

Benutzeranleitung, Softwaredesign, Schema- und Testreferenz wurden aktualisiert.
Kein Zugriff auf die Produktivdatenbank, keine produktive Migration, kein
Live-Abgleich und kein Serverneustart. Die Migration wurde ausschließlich an
isolierten Testdatenbanken geprüft; vor produktivem Update ist ein konsistentes
Backup erforderlich. Noch kein Merge/Build/Deployment dieses Änderungspakets.

## 2026-12-10 – Fotoinventur mit Turm- und Boxnummern

Auf ausdrücklichen Auftrag wurden die 11 Detailfotos und vier nachgereichte
Ansichten abgeglichen. Die vorhandenen handschriftlichen Türme 1/2 bilden den
Start; insgesamt 28 Türme und 333 sichtbare Boxpositionen sind dokumentiert.
Überlappende Aufnahmen und zwei Ansichten desselben Eckturms wurden zusammengeführt.
276 bestehende Kopien erhielten den Lagerplatz, 43 Kopien für 41 zuvor fehlende
Sammlungs-Setnummern wurden mit neuen Boxnummern 441–483 und Status `unknown`
angelegt. Keine Teilevollständigkeit wurde aus Bildern abgeleitet. Elf Boxen ohne
sichtbare ID haben bestehende Kandidaten; zwei unklare Etiketten und die doppelte
Beschriftung 84/6989-1 blieben offen. Alle Vorschläge, neue Boxnummern und 159 nicht
eindeutig zugeordnete vorherige Sammlungseinträge sind als lokale CSV erfasst.
Nicht erkannte Einträge gelten nicht als physisch fehlend.

Vorheriger SQLite-Backup-Punkt, isolierter Probelauf, absichtlicher Rollback
einschließlich Schema und unveränderter zweiter Lauf wurden geprüft. Produktiv
wurde ausschließlich die neue Lagerplatzmigration mit Prüfsumme journalisiert
und der validierte Fotoauftrag atomar gespeichert. Die vier alten Setfelder aller
435 bisherigen Kopien sowie Prüfsummen aller 31 anderen Tabellen blieben erhalten;
48 vorhandene Fremdschlüsselverletzungen wurden nicht vermehrt. Kein App-Start,
Scheduler oder Serverneustart. Erster unabhängiger Nur-Lese-Abgleich: 478 Einträge,
319 Lagerplätze, höchste Boxnummer 483.

Später erschien ein neues Transaktionsjournal. Normaler Nur-Lese-Zugriff verlangt
Recovery; Recovery mit diesem Journal scheitert ausschließlich auf einer
entbehrlichen Kopie. Eine stabile Hauptdateikopie allein besteht `quick_check`,
enthält alle 319 Zuordnungen und stimmt mit dem Probelauf überein. Zusätzliche
geprüfte Sicherung nach der Operation erstellt. Produktive Datei und Journal
blieben bei dieser Untersuchung unverändert; Herkunft, paralleler Zugriff oder
Synchronisierung sind noch zu klären. Keine Reparatur/Restore ausgeführt.

[Fotoinventurbericht](history/2026-12-10-fotoinventur.md) und Benutzeranleitung
wurden ergänzt, der Bericht zentral indexiert. Daten-/Operationsartefakte und
CSV liegen lokal unter `data/output/fotoinventur-20261210/`, Sicherungen unter
`data/instance/backups/`. Noch kein Merge/Build/Deployment; die Anzeige der neuen
Lagerplätze benötigt den lokal vorbereiteten Anwendungscode.

## 2026-12-10 – Gezählt vorhandene Ersatzteile priorisieren

Die Setpflege bietet **Zählung bereinigen · Modellteile zuerst** für sämtliche
Treffer der aktuellen Filterauswahl, auch auf weiteren Ergebnisseiten. Positive
gezählte Ersatzmengen derselben Setkopie, Teilenummer und Farbe decken fehlende
Modellmengen in beiden Inventarmodellen. Aus 3/4 Modellteilen + 1/1 Ersatzteilen
wird 4/4 + 0/1; physische Gesamtmenge, Sollmengen, Status und Lagerplätze bleiben
erhalten. Originalverpackte Kopien werden übersprungen. Doppelte Bedarfszeilen
verbrauchen Quellen nur einmal; Wiederholung verändert ohne neue Eingaben nichts.

Sitzungsgebundenes Formulartoken, strikt geprüfter Auswahlumfang und bedingte
Updates gegen alte Mengen/Identitäten schützen die Aktion. Veraltete Werte oder
Speicherfehler rollen alle Transfers zurück. Kein neues Schema nötig und keine
Bereinigung als Nebeneffekt eines Lesezugriffs. Ein lesender Abgleich vor dem
später aufgetretenen Journal fand 20 umtragbare Teile in 14 produktiven Sets;
diese Mengen wurden nicht produktiv verändert.

Verifikation: 19 neue Regressionen einschließlich Grenzen, Minifigurenteilen,
Wiederholung, 28 Sets über Seitengrenzen, CSRF, ungültigen/doppelten Filtern und
Rollback bei Konflikt/Commitfehler. Gesamtlauf nach Abschluss: **901 bestanden,
1 Windows-Symlink-Skip, 79,11 % Coverage**. Echte Browserabläufe bei 1440 Pixeln
und bei 390 Pixeln ohne JavaScript bestanden mit Tastatur, CSRF, Filtererhalt,
Mengenprüfung und Wiederholung; ausschließlich synthetische Testdatenbanken.
Ruff/Format und BasedPyright bestanden. Benutzeranleitung, Softwaredesign,
Schema- und Testreferenz wurden aktualisiert; lokale Markdown-Links geprüft.
Kein produktiver Mengenlauf, Merge, Build oder Deployment dieses Pakets.

## 2026-12-10 – Datenbanklesefehler im Healthcheck erkennen

Die gemeldeten Serverlogs zeigen `disk I/O error` beim Setlisten-Lesen, aber
HTTP 200 beim Healthcheck. Als unabhängig reproduzierbarer Codefehler wurde
festgestellt, dass `/health` bisher nur `SELECT 1` ausführt. Der lokale Fix liest
jetzt mit `LIMIT 1` aus `user_sets`, ohne einen Commit auszulösen. Leere lesbare
Sammlungen bleiben gesund, echte Lesefehler liefern im bestehenden HTTP-Vertrag
500 mit generischer Fehlerantwort und Rollback.

Die neue Regression war am alten Code rot (fälschlich HTTP 200 bei simulierter
nicht lesbarer Sammlungstabelle). Danach bestanden beide neuen Tests und sechs
bestehende Hauptseitenverträge: 8 bestanden. Ruff und Formatprüfung bestanden.
Docker-Anleitung und Testreferenz wurden ergänzt. Dies behebt die Überwachung,
keine beschädigte oder nicht erreichbare Dateiumgebung.

Der gemeldete laufende Container `3fb82d5a6676` ist im hier erreichbaren
Docker-Kontext `desktop-linux` nicht vorhanden; dort läuft kein Container.
Server-/Mount-Pfad wurde angefragt. Verifizierte Sicherungen vor und nach der
Fotoinventur liegen bereit; der spätere Journalzustand ist im
[Fotoinventurbericht](history/2026-12-10-fotoinventur.md) dokumentiert. Keine
produktive Recovery, kein Journal-Löschen, Restore oder Serverneustart; eine
solche Operation benötigt die passende konkrete Produktionsanweisung.

## 2026-12-10 – Benutzer-Wiederherstellung und älteren Bestand abgleichen

Der Benutzer meldet die Wiederherstellung der als
`before-photo-locations-20261210` bezeichneten Datenbank und ein wieder laufendes
System. Der anschließende reine SQLite-Leseabgleich zeigt hier 425 Einträge bis
Box 430, keine Lagerplatzspalte und kein Transaktionsjournal. Der Benutzer hat
425 Einträge auch im laufenden System bestätigt.

Die hier erhaltene Sicherung mit dem genannten Namen enthält nach unabhängigem
Nur-Lese-Abgleich jedoch 435 Einträge bis Box 440. Die zehn zusätzlich gesicherten
Boxen 431–440 sind im [Fotoinventurbericht](history/2026-12-10-fotoinventur.md)
aufgeführt. Damit ist der aktuelle Bestand älter als die geprüfte Vorher-Sicherung;
der Grund für den abweichenden Inhalt der eingespielten Datei bleibt offen.

Der Fotoinventurbericht kennzeichnet den Import als zurückgenommen; Manifest,
CSV, historische Quittung und Sicherungen bleiben erhalten. Boxnummern 441–483
sind nach dem Restore keine bestätigten aktuellen Zuordnungen. Die frühere
Bereinigungs-Vorausberechnung darf ebenfalls nicht ungeprüft auf den älteren
Bestand übertragen werden. Keine erneute produktive Datenänderung, Migration,
Recovery oder Wiederherstellung durch den Agenten. Keine Codeänderung und daher
kein erneuter Testlauf nötig; lokale Dokumentationslinks wurden geprüft.

## 2026-12-10 – Autorisierte Offline-Einspielung abschließen

Nach ausdrücklicher Benutzerbestätigung **„Server gestoppt, Sync pausiert“** wurde
der 425er-Zwischenstand konsistent gesichert und mit der vollständigen
435er-Sicherung verglichen. Letztere enthält neben zehn zusätzlichen Sets auch
neuere Zählstände; gegenüber dem älteren Stand unterscheiden sich 22 bestehende
Setzeilen sowie 448 reguläre und 147 Minifigurenteilzeilen. Lose Teilelager und
Warehouse-Bestände sind zwischen beiden Ständen gleich. Die 435er-Sicherung wurde
als Basis verwendet; alle Zwischenstände bleiben erhalten.

Auf einer isolierten Kopie wurden Lagerplatzmigration, 276 bestehende
Fotozuordnungen und 43 neue `unknown`-Kopien erneut angewendet. Anschließend
wurden mit dem vorhandenen Service 20 Ersatzteile in 14 Sets auf Modellbedarf
umgetragen (40 Mengenzeilen). SQLAlchemy-Lese-/Schreibzugriff, Wiederholung beider
Abläufe ohne weitere Änderung, vollständige Integrität sowie Erhaltung der
gezählten Menge je Setkopie/Teilenummer/Farbe wurden geprüft. Alle anderen
Mengenzeilen, Sollmengen, Status und Beziehungen blieben gegenüber der gewählten
435er-Basis erhalten; keine neuen Fremdschlüsselverletzungen (48 zuvor vorhanden).

Die Schutzprüfung erkannte vor dem ersten Austauschversuch zwei nachlaufende
Änderungen an `label_printed` von Box 184 und 189 und brach diesen Versuch vor
einem produktiven Austausch ab. Nach vollständigem erneutem Tabellenvergleich
wurden genau diese neuen Markierungen in die vorbereitete Datei übernommen.
Ein erneuter Dateiprüfsummenvergleich bestätigte den stabilen Ausgangsbestand.

Nach zusätzlichen Sicherungen vor/nach der Operation wurde die geprüfte
Kandidatendatenbank über die SQLite-Backup-API im Zielverzeichnis bereitgestellt,
geschlossen und atomar eingesetzt. Frische Nur-Lese-Verbindungen zur installierten
Datei bestätigen **478 Sets, 319 Lagerplätze, höchste Boxnummer 483**,
`integrity_check = ok`, vollständige Übereinstimmung mit dem vorbereiteten
Tabellenbestand und keine Journal-/WAL-/SHM-Dateien. Die zuvor fehlgeschlagene
Dreamzzz-Listenabfrage liest 38 Zeilen. Box 84 bleibt wegen doppelter Beschriftung
ohne Zuordnung.

Sicherungen: `before-offline-update-20261210-172138.db` und
`after-offline-update-20261210-172138.db` unter `data/instance/backups/`.
Vergleich, Validierung, Mengenänderungen und Installationsquittung unter
`data/output/fotoinventur-20261210/offline-20261210-172138/`. Der
[Fotoinventurbericht](history/2026-12-10-fotoinventur.md), die Testreferenz und der
lokale Abschlussstatus wurden aktualisiert; lokale Dokumentationslinks geprüft.
Keine neue Codeänderung, daher kein weiterer vollständiger Testlauf; maßgeblich
sind hier die tatsächlich ausgeführten Prüfungen der realistischen Kopie und
installierten Datei. Kein App-Start, Scheduler, Serverneustart oder Deployment.
Die entfernte Laufzeit und eine spätere Synchronisierung sind noch nicht geprüft.

## 2026-12-10 – Gesamtes Änderungspaket für main prüfen

Der Benutzer beauftragt die Übernahme aller offenen Änderungen auf `main`.
Das Paket umfasst getrennten Modell-/Ersatzteilfortschritt, Setbox-Lagerplätze,
gezieltes Umtragen gezählter Ersatzteile, den lesenden Healthcheck sowie die
bislang offenen Bibliotheksunterlagen und optionale MyBricks4U-Downloadhilfe.
Sammlungsdateien, Sicherungen, heruntergeladene Quellen und lokale Foto-CSV
bleiben außerhalb des Git-Pakets.

Vor Veröffentlichung wurde die Downloadhilfe gegen fremde/unsichere
Weiterleitungen, Zugangsdaten und Sonderports abgesichert. Temporäre Dateien
werden auch bei Schreibfehlern erst nach Schließen des Handles entfernt;
nicht endliche Wartezeiten werden abgewiesen. Acht isolierte Tests prüfen
Weiterleitungen, Timeout/Größenlimit, Fehlerbereinigung und Wiederholung ohne
Netzwerkzugriff. Kein kompletter Live-Download wurde damit nachgewiesen.

`.gitattributes` verhindert Zeilenendenkonvertierung an unveränderlichen
Migrationen. Ein echter temporärer Git-Index mit `core.autocrlf=true` bestätigt
bytegleichen Checkout. Die bereits angewendeten Migrationsdateien wurden nicht
verändert; insbesondere bleibt die Lagerplatzmigration prüfsummengleich.

Verifikation des Paketstands: **912 Python-Tests bestanden, 1 ausgewiesener
Windows-Symlink-Skip, 79,11 % Coverage**, 30 JavaScript-Tests bestanden.
Die beiden neuen Browserabläufe wurden bei 1440/390 Pixeln erneut erfolgreich
ausgeführt, einschließlich Mengenbereinigung auf Mobilgeräten ohne JavaScript.
Ruff/Format und BasedPyright bestanden; 15 geänderte Markdown-Dateien mit
173 lokalen Links/Ankern geprüft. Git-Hooks bleiben für Commit und Push aktiv.
Dies sind lokale Freigabeprüfungen; Remote-CI und Image-Veröffentlichung werden
anschließend am konkreten GitHub-Commit verfolgt. Kein produktiver App-Start,
Serverneustart oder zusätzlicher Datenbanklauf gehört zu diesem Git-Auftrag.

## 2026-12-10 – CI-Werkzeugumgebung von Projektpaketen trennen

[PR #32](https://github.com/Kornhaas/Brick_Manager/pull/32) wurde nach vier
erfolgreichen PR-Workflows auf `main` übernommen (Commit
`2afc64891fefa8a4c87c5c23bcd7f5498bd3a9cb`). Die Linux-Docker-Tests bestanden
mit 913 Fällen. Der anschließende Veröffentlichungsworkflow scheiterte jedoch
bereits bei der Installation, ebenso der Pylint-Job: Poetry installierte
Projektpakete in seine eigene globale Umgebung. Während des parallelen
Downgrades von `distlib` 0.4.5 auf die gesperrte Version 0.4.4 konnte das von
Poetry verwendete `virtualenv` vorübergehend `distlib` nicht importieren.
Der Docker-Builder isoliert Poetry bereits unter `/opt/poetry` und blieb unverändert.

Docker-Testjob, Python-Testworkflow und Pylint legen Projektabhängigkeiten nun
in einer eigenen `.venv` ab (`virtualenvs.create=true`, `virtualenvs.in-project=true`).
Damit bleibt Poetries Werkzeugumgebung während der Projektinstallation bestehen.
Keine Paketversion, Sperrdatei, Anwendungsschnittstelle oder Freigabeschranke
wurde verändert. Der Docker-Build bleibt von erfolgreich ausgeführten Tests
abhängig.

Die drei neuen Regressionen führten die tatsächlichen Workflow-Konfigurationsbefehle
in temporären Projekten aus und waren am alten Stand rot: Python lief global.
Nach dem Fix laufen die Kindprozesse jeweils in der eigenen `.venv`, ohne globale
Site-Packages. Mit den drei bestehenden Release-Gate-Verträgen bestanden alle
sechs fokussierten Tests. Ruff/Format, YAML und lokale Markdown-Verweise geprüft.
Die Tests ändern keine globale Poetry-Konfiguration und benötigen keinen
Netzwerkzugriff. Docker- und Testanleitung sind aktualisiert. Der tatsächliche
erneute GitHub-Lauf bleibt der Nachweis für die korrigierte Installation.

## 2026-12-10 – Turm und Position auswählen, unten bei 1 beginnen

Die Setdetailseite verwendet getrennte native Dropdowns für Turm und Position.
Position 1 ist unten. Beide Werte werden gemeinsam validiert, gespeichert und
bei einem Netzwerkfehler zum erneuten Speichern erhalten; eine ungültige Auswahl
verhindert auch andere Änderungen desselben Requests. Löschen und normale
Formularübermittlung funktionieren ebenfalls. Bestehende freie Ortsangaben
bleiben durch die Beibehalten-Option erhalten. Die Auswahl wächst über vorhandene
Nummern hinaus, gemeinsame physische Plätze bleiben möglich. Der bisherige
Text-Schreibvertrag bleibt für ältere Aufrufer erhalten.

Die neue Vorwärtsmigration rechnet bekannte Fototürme anhand ihrer vollständigen
Höhe um. Ungeklärte physische Boxen zählen bei der Höhe mit; unbekannte oder
widersprüchliche Türme werden nicht geraten. Nach ausdrücklicher Bestätigung des
gestoppten Servers wurden 319 Lagerplätze auf einer gesicherten Kopie umgerechnet
und atomar installiert. Alle 478 Einträge und sämtliche anderen Felder bleiben
erhalten. Frische Nur-Lese-Prüfung: Integrität ok, alle 31 übrigen Tabellen
unverändert, 48 bestehende FK-Verletzungen unverändert, keine Nebendateien.
Vorher-/Nachhersicherungen, SHA-256-Schutz und doppelte Migrationsprobe sind im
[Fotoinventurbericht](history/2026-12-10-fotoinventur.md) belegt. Der ursprüngliche
Fotoexport bleibt erhalten; ein zusätzlicher Export enthält beide Zählrichtungen.

Verifikation: 56 fokussierte Tests; vollständige Suite 931 bestanden, ein
Windows-Symlink-Skip, 79,30 % Coverage. Alle drei neuen Browserabläufe bei
1440/390 Pixeln einschließlich Formularen ohne JavaScript sowie beide
aktualisierten Build-Readiness-Abläufe bestanden mit isolierten Datenbanken.
Node: 30 Tests; Ruff/Format und BasedPyright bestanden. Benutzeranleitung,
Softwaredesign, Schema- und Testreferenz sind aktualisiert. Lokale Markdown-Links
werden vor dem Commit geprüft. Kein produktiver App-Start, Serverneustart oder
Fortsetzen des Syncs. Remote-CI und Image-Veröffentlichung werden am zugehörigen
Commit verfolgt; die Offline-Prüfung belegt keinen gestarteten Server.

## 2026-12-11 – SQLite-Betrieb und Importvorfall bewerten

Die Betriebsbewertung vergleicht SQLite mit einem eigenen PostgreSQL-Dienst.
Für die bestehende Nutzung bleibt SQLite eine tragfähige Option, wenn aktive
Dateien aus OneDrive herausgelöst, große Importphasen kontrolliert und nur
fertige konsistente Backups synchronisiert werden. PostgreSQL bleibt eine
Alternative bei stärkerer Schreibparallelität; keine Engine-Umstellung wurde
beauftragt oder ausgeführt. Der [Vorschlag](plans/architecture-usability-improvements.md#vorschlag-sqlite-betrieb-und-katalogimporte-stabilisieren-11-dezember-2026)
nennt Komponenten, Abnahme und Rollbackgrenzen. Die
[Konfigurationsreferenz](reference/configuration.md#laufende-datenbank-und-dateisynchronisierung)
beschreibt die beobachtete Sync-Grenze. Keine Änderung des aktuellen Schemas,
App-Startvertrags oder Architektur-Iststands erforderlich.

Nach dem gemeldeten Katalogabbruch lieferte eine Nur-Lese-Verbindung
`SQLITE_READONLY_ROLLBACK`. Die erste durch stabile Prüfsummen gesicherte Kopie
außerhalb von OneDrive kombinierte eine 82.907-Seiten-Hauptdatei mit einem
Journal für ursprünglich 82.920 Seiten; deren Recovery-Prüfung war nicht ok.
Sie wurde nicht zurückgespielt. Nach Bestätigung des gestoppten Servers und
abgeschlossenen OneDrive-Syncs wurde eine zweite Kopie erstellt und ausschließlich
dort SQLite-Recovery geprüft: `integrity_check=ok`, 478 Sets, 319 Lagerplätze,
Boxnummern bis 483. Die neun verglichenen Sammlung-/Konfigurationstabellen
stimmen vollständig mit der zuletzt geprüften Sicherung überein. Das aktuelle
Katalogmanifest enthält alle zwölf Dateien, ist aber noch `running` und markiert
eine Überlappung; 61 Fremdschlüsselverletzungen sind sichtbar. Das beweist keinen
neuen Schaden an Sammlungsdaten und ist keine Freigabe der Katalogabdeckung.

Beweiskopien, Prüfsummen und Inspektion liegen außerhalb des synchronisierten
Ordners unter `.codex/recoveries/brick-manager-20261211-133556` und
`brick-manager-20261211-133921` im Benutzerprofil. Der Verweis auf die zweite
Prüffassung steht lokal in `data/output/latest-catalog-recovery.txt`. Originale
wurden nicht geändert, Journale nicht gelöscht, keine ältere Sicherung eingespielt,
kein Server gestartet und keine Migration ausgeführt. OneDrive bleibt gemäß
Nutzervorgabe aktiv. Geprüft wurden vorhandener Code, Compose, Nur-Lese-Zugriffe,
stabile Kopien und deren Wiederherstellbarkeit; keine neue Anwendungstest-Suite
für diese Dokumentations-/Betriebsbewertung erforderlich. Die ursprüngliche
Importexception und der wieder laufende Server sind damit noch nicht verifiziert.

Aus der zweiten Prüffassung wurde zusätzlich per SQLite-Backup-API eine
eigenständige `verified-current-collection.backup.db` außerhalb von OneDrive
erzeugt und erneut mit Integritätsprüfung/478 Setkopien geprüft. ORM-Lesen auf
dieser Datei erfolgte über eine ausdrücklich nur lesende Verbindung ohne
Produktions-App-Import. Die vorhandene Katalogabschlussprüfung lief dort in
1,398 Sekunden durch und meldete eine fehlende Teilenummer-Referenz in
`rebrickable_part_relationships`; der gemeldete Langzeit-Lock wurde dabei nicht
reproduziert. 85 lokale Markdown-Links/Anker in den drei geänderten Dokumenten
geprüft, Whitespace-Prüfung bestanden. Keine Umstellung oder Wiederinbetriebnahme
der Produktion Bestandteil dieses Nachweises.

## 2026-12-11 – SQLite-Volume, gemeinsame Entwicklung und sichere Katalogübernahme

Auf Nutzerauftrag bleibt SQLite erhalten. Die aktive Datenbank wird über ein
explizit initialisiertes externes Docker-Volume betrieben; große Anleitungen und
Uploads bleiben am bisherigen Ort eingebunden. Der zusätzliche Entwicklungsdienst
liest denselben Bestand und den synchronisierten Quellcode, hält Cache/Ausgaben/
Logs getrennt und kopiert nicht den rund 250 GB großen Datenordner. Die SQLite-
Datei ist rund 340 MB groß. OneDrive bleibt gemäß Vorgabe aktiv und erhält nur
fertige konsistente Sicherungen. Der [Betriebsablauf](guides/docker.md#sqlite-volume-und-gemeinsame-entwicklung)
beschreibt den einmaligen Umzug, das ersetzende PowerShell-Startskript sowie die
Entwicklung auf Port 5001; die Produktion bleibt auf Port 5000.

`collection_volume_service` prüft Quelle/Journal mit stabilen Prüfsummen,
Recovery ausschließlich auf einer Arbeitskopie, Integrität und sämtliche
Tabellen vor einer überschreibungsfreien Installation im Volume. Eine separate
Sicherung und ein Initialisierungsmarker verhindern das unbemerkte Starten einer
leeren Sammlung. Die PowerShell-Einstiege prüfen native Docker-Exitcodes und
den Bestand vor `up`; ein laufender Writer verhindert die Initialisierung.
Der Lesemodus verwendet `mode=ro`, `query_only=ON` und einen Request-Guard,
überspringt Migrationen/Tabellenerzeugung/Scheduler und verhindert Dashboard-
Snapshot-Schreibzugriffe. Der physische Datenbank-Mount ist ebenfalls read-only.

Katalogdateien werden nun in begrenzten Blöcken außerhalb der aktiven Datenbank
vorbereitet. Eine Prozesssperre schützt Hintergrund- und synchronen Einstieg.
Erst nach allen Dateien werden die Katalogtabellen gemeinsam in einer Transaktion
übernommen. Aktuelle Nutzerzeilen bleiben erhalten; referenzierte alte Katalog-
eltern werden vor dem Ersetzen bewahrt. Fehler rollen die gesamte Übernahme
zurück. Unterbrochene alte Generationen werden nur bei exklusiv gehaltener Sperre
als fehlgeschlagen markiert. Abschlussvalidierung läuft vor der Statusmutation,
damit Autoflush während der Prüfung keinen Writer blockiert. Im lokalen Volume
wird WAL aktiviert; Leser bleiben möglich, Schreiber können während der Übernahme
warten (Verbindungswartezeit 45 Sekunden). Das Importfortschrittsregister bleibt
prozesslokal; es wurde keine verteilte Jobqueue eingeführt.

Verifikation: vollständige Suite **959 bestanden, ein Windows-Symlink-Skip**,
79,59 % Coverage; BasedPyright ohne Fehler/Warnungen, Ruff/Format grün, 30 Node-
Tests bestanden und 176 lokale Markdown-Links/Anker in elf Dokumenten geprüft.
Neue Tests führen die echten
PowerShell-Skripte mit Docker-/HTTP-Grenzen, echten Hot-Journal-Abbruch, spätes
CSV-Fehlschlagen, transaktionales Publikations-Rollback, parallele WAL-Leser,
unblockierte zweite Writer während der Validierung und zwei Prozesse für die
Importsperre aus. Typisierung erhält führende Nullen und wörtliche `NA`-Kennungen/-Namen;
ungültige numerische Kennungen werden vor der Veröffentlichung abgewiesen.
Ein Linux-Docker-Ablauf mit synthetischen Daten bestand:
leeres Volume abweisen, geprüfte Initialisierung samt Backup, kein Überschreiben,
gleichzeitige Produktion/Lesemodus-Entwicklung, Setdetail/Dashboard, 423 auf POST
und keine Snapshot-Schreibänderung. Dieser Standardbibliothek-/Docker-Ablauf ist
zusätzlich in den veröffentlichenden Image-Workflow aufgenommen.

Ein realistischer Lauf auf einer wegwerfbaren Kopie der geprüften Sammlung
publizierte **1.576.726 Inventarzeilen in 24,554 Sekunden** (lokales Windows/Python,
keine Produktions-Latenzzusage). Alle Tabellenzeilenzahlen und sämtliche Inhalte
außerhalb des Katalogs blieben erhalten, `integrity_check=ok`, dieselben 61
vorhandenen FK-Verletzungen. Der geprüfte Sicherungsquellstand blieb bytegleich.
Die lokale Quittung liegt unter `data/output/sqlite-volume-publication-benchmark.json`.
Architektur, Konfiguration, Tests und Betriebsanleitung sind aktualisiert;
kein neues Schema, keine Änderung bereits angewandter Migrationen. Die ursprüngliche
Importexception bleibt unbewiesen; der reproduzierte Autoflush-Writer-Lock und die
gefährdete synchronisierte Dateiablage sind gezielt adressiert. Der entfernte
Server wurde nicht gestartet, sein Volume noch nicht eingerichtet und sein
externes Startskript nicht direkt verändert. Diese Bedienerschritte folgen erst
mit dem geprüften veröffentlichten Image gemäß Anleitung.

## 2026-12-11 – Linux-Berechtigungen der Docker-Testbereinigung korrigieren

[PR #35](https://github.com/Kornhaas/Brick_Manager/pull/35) wurde nach vier grünen
PR-Workflows auf `main` übernommen (`5c7b5f9abaf46aed165a4d27c5ad0b0a8a64e653`).
Der anschließende veröffentlichende Linux-Lauf bestand Container-Start sowie
sämtliche Prüfungen für Initialisierung, gemeinsamen Bestand und Lesemodus.
Der Gesamtjob scheiterte danach bei `TemporaryDirectory.cleanup()`: Der
Container hatte den temporären Backup-Bind-Mount auf seinen Anwendungsnutzer
übereignet; der nicht privilegierte GitHub-Runner konnte dort keine Dateien
entfernen. Unter Docker Desktop/Windows war dieser Eigentümerkonflikt im lokalen
Test nicht aufgetreten. Es war kein Fehler der Produktivdatenbank oder der
Anwendungsprüfungen; kein Serverbetrieb wurde gestartet.

Der Docker-Test setzt nun vor seiner lokalen Dateibereinigung ausschließlich
seinen eigenen `brick-volume-smoke-*/backups`-Ordner per kurzlebigem Container
auf die UID/GID des ausführenden Linux-Nutzers zurück. Andere Pfade werden
abgewiesen; keine unterdrückten Fehler, keine Rechteänderung an produktiven
Ordnern. Zwei Regressionen für Argumente/Mount und Fremdpfad-Abweisung bestanden,
Ruff/Format ebenfalls. Die [Testanleitung](guides/testing.md) ist aktualisiert.
Keine Anwendungs-/Schema-/Produktionskonfiguration verändert; weitere
Architekturreferenzen benötigen deshalb keine Anpassung. Der erneute Linux-
Workflow ist der abschließende Nachweis der echten Bereinigung.

## 2026-12-20 – BrickLink-Nummern in der Desktop-Teilesuche

Der Katalogaufruf für 18929c02 lieferte im Regressionstest zunächst 404.
Die API löst diese Nummer offline zu 65096 auf und prüft weitere unbekannte
Nummern über Rebrickable, damit der Client mit der lokalen Teilenummer weiterarbeitet.
Softwaredesign, Referenzarchitektur, Konfiguration und Testanleitung ergänzt.
Auf Basis von main bestanden 57 Tests der Desktop-, Lagerkompatibilitäts- und Standort-API mit
isolierter Datenbank ohne Coverage-Messung. BasedPyright prüfte Route und Dienst
ohne Befund. Keine Live-Abfrage bei Rebrickable und kein Deployment.

## 2026-12-22 · Bestätigte Fotobox-Aufnahmen sammeln

Der Client speichert nach „OK, lernen“ die Auswahl samt Bildpaar lokal und
überträgt sie an den getrennten [Fotodienst](reference/shared-library.md).
So lassen sich im Sortierablauf reale Beispiele ohne Bestandsänderung sammeln.
Keine Änderungen an Flask, Datenbankschema oder Manager-API. Die Betriebsdetails
liegen im Client-Projekt. Auf dem isolierten Release-Stand bestanden 115 Client-
und 8 Servertests. Ruff und mypy waren fehlerfrei. Auf PlexServer lieferten
zwei Uploads in einem temporären Container genau einen Datensatz. Am aktiven
Dienst wurden Authentifizierung und Ablehnung unvollständiger Daten geprüft.
Client auf ALIENPC gestartet, Kamera 0 dort nicht verfügbar. Kein Test mit
echtem Teil und kein Modelltraining.

## 2026-12-22 – Fachliste für den Erkennungsclient

Die Desktop-API liefert bis zu drei Kategoriefächer für die manuelle Platzwahl. 23 isolierte Routentests bestanden, einschließlich Rangfolge, Gleichstand und leerer Liste. Die produktive Prüfung erfolgt beim Rollout. Details im [Softwaredesign](architecture/software-design.md).

## 2026-12-27 · Fotoabgleich und Etiketten für Teilefächer

Die Teilebox-API und der MCP-Adapter prüfen vollständige Fächer vor einer
bestätigten Änderung. Teilfotos ergeben keine ausführbaren Pläne. Ein fehlender
Fundort entfernt keine Stückzahlen. Die Druckliste trennt kleine und große
Etiketten im bestehenden Layout. Fotos bleiben beim Client. Die API verarbeitet
nur strukturierte Angaben. Keine neue Migration oder Abhängigkeit.

58 gezielte Tests einschließlich MCP-Transport, Ablauf, Rollback und PDF-Erzeugung
sowie der JavaScript-Test zur getrennten Bestätigung bestanden. Ruff geprüft.
Die Bildauswertung und ein physischer Ausdruck sind nicht automatisiert getestet.


## 2026-12-27 · Abhängigkeiten und Trivy-Protokoll

Der Workflow prüft den Build-Digest, zeigt Paketmeldungen aus dem SARIF-Bericht
auch bei fehlgeschlagenem Scan an und lädt den Bericht weiterhin hoch. Sonstige
Treffer werden ohne sensible Fundtexte protokolliert. Alle Schweregrade bleiben
blockierend. Für die PDF-Tests ist pypdf 7.4.2 die neue Mindestversion.

Lauf 210 am veröffentlichten Image mit Trivy 0.77.0 nachvollzogen und die Ausgabe
mit echtem SARIF geprüft. 74 Workflow- und PDF-Tests bestanden. pip-audit meldete
für pypdf 7.4.2 keine bekannten Befunde. Für Pillow 13.0.0 ist CVE-2026-137940
offen. Es liegt noch keine korrigierte Veröffentlichung vor. Die direkte Verwendung
von ImageMath wurde im Anwendungscode nicht gefunden.

## 2026-12-27 · Fachkorrektur und Druck voller Etikettenbögen

Die [Fachkorrektur](guides/set-location-api.md) berücksichtigt mehrere Teile je
Box. Die Nummerierung beginnt links unten. Die [Boxpflege](guides/user-guide.md)
bietet volle Bögen mit 24 großen oder 40 kleinen Etiketten an. Der Druckbereich
zeigt größere Bilder und Fach/Box, damit die Zuordnung beim Bekleben klar bleibt.
Es ist keine Schemamigration erforderlich.

Im separaten Arbeitsverzeichnis auf Basis von main bestanden 94 gezielte
Python-Tests und drei Node-Tests. Ruff, Formatprüfung und BasedPyright für
die betroffenen Module erfolgreich. Die Prüfung umfasst keine vollständige
Testsuite und keinen physischen Ausdruck.

## 2026-12-27 · Neues Etikettenlayout auf PlexServer aktiviert

Die geprüften Etikettenänderungen wurden in main integriert und der
Etikettendienst im bestehenden Produktionsimage aktualisiert, damit
die bisherigen lokalen Erweiterungen bestehen bleiben. Die [Betriebsanleitung](guides/docker.md)
beschreibt die zusätzliche Compose-Datei. Health erfolgreich. Auf einem
Testbogen des Servers mit 40 kleinen Etiketten wurden zehn Boxen geprüft.
Die PDF enthält alle zugehörigen Teilenummern, auch bei einem Teil ohne
eigenes Bild. Die Vormerkungen blieben nach dem Download erhalten.
Kein physischer Druck und keine Druckbestätigung.

### 2026-12-29 – Besser erkennbare Teileboxetiketten

Die Vorlage druckt die Kategorie grün und die Adresse in der Reihenfolge
Schrank/Fach/Box blau. Die Bildauswahl bevorzugt für schwarze und farblich
unsortierte Teile ein farbiges Bild derselben Teilenummer. Boxpflege,
Neudruckliste und Behälteretiketten verwenden diese Auswahl. Die
[Benutzeranleitung](guides/user-guide.md#boxetiketten-drucken) und das
[Softwaredesign](architecture/software-design.md) beschreiben den Ablauf.
86 gezielte Tests bestanden. Ruff und die Typprüfung für die betroffenen
Produktionsmodule waren erfolgreich. Ein gerenderter Avery-3657-Bogen mit
6003 in Rot und 32177 in Orange diente der Sichtprüfung. Ein Papierausdruck
und ein Deployment waren nicht Teil der Prüfung.

Im Gesamtlauf bestanden 1115 Tests, einer wurde übersprungen. Drei
Release-Tests scheiterten beim Lesen der Workflow-Datei mit der Windows-
Standardkodierung. Alle drei bestanden im separaten UTF-8-Lauf.

## 2026-12-29 – Gemeinsame Boxen für Nummernvarianten und verwandte Formen

Der Scanner verwendet die numerische Basis als gemeinsame Lagernummer und kann
verwandte Form- und Alternativteile in einer eindeutigen Familienbox anzeigen.
Die getrennte Lagerung ist explizit wählbar. Im lokalen Katalog haben 62712
und 92013 denselben Katalogbezug zu 57910, mit 67696 als Alternative. Eine
direkte Nachfolgerichtung ist darin nicht hinterlegt. Geprüft mit lesendem
SQLite-Abgleich, 29 isolierten Server-Vertragstests und 154 Clienttests
(Qt offscreen, ohne lokale AlienPC-Kopien). Der Server-Gesamtlauf hatte
1117 bestandene Tests und einen Skip. Drei Release-Tests mit Windows-
Dekodierfehler bestanden beim erneuten Lauf mit UTF-8. Kein Deployment und kein
Produktivschreibzugriff. [Bedienung](guides/warehouse.md#gemeinsame-variantenbox-im-scanner)

## 2027-01-01 · GitHub-Sicherheitsprüfung und CI

Der Abgleich mit GitHub ergab 13 Bandit-Meldungen und einen Trivy-Befund auf
`main`. Der Sitemap-Import verwendet jetzt defusedxml und lehnt DTDs ab.
SQLAlchemy erzeugt die Bezeichner für die Katalogübernahme und den
Inhaltsvergleich bei der Volumenkopie. Der lokale HTTP-Test verwendet eine
direkte Loopback-Verbindung. Zwei Integrationstests brauchen externe Programme.
Dort ist der aufgelöste Programmpfad mit separaten Argumenten dokumentiert.
Die Konfiguration verwendet einen leeren Standardwert für Rebrickable.

Actions für Containerbau, Artefakte und SARIF wurden aktualisiert. Die
Docker-Tests verwenden den gebauten Digest. Der Coverage-Upload erhält seine
OIDC-Berechtigung in einem eigenen Job. Die vier Release-Gate-Tests und
Actionlint liefen lokal erfolgreich. Die fokussierten Tests für die Änderungen
an den Python-Modulen und die lokale Prüfung der gemeldeten Bandit-Regeln
waren erfolgreich. Der Testbetrieb verwendet ausschließlich Testdaten.

`make audit` meldete Pillow 13.0.0 (CVE-2026-137940). Am 1. Januar war auf
PyPI noch keine korrigierte stabile Version verfügbar. Der Hersteller plant
13.1.0 für den 2. Januar. Der Trivy-Befund bleibt bis zu einer geprüften
Aktualisierung sichtbar.

Die vollständige lokale Serversuite ergab 1074 bestandene Tests und einen
plattformabhängigen Skip bei 81,21 Prozent Abdeckung.
