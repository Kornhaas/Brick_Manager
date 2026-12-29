# Referenzarchitektur

## Zweck und Leitprinzipien

Brick Manager ist ein einzelner Flask-Prozess mit servergerendertem Web-UI, einer kleinen JSON-API für vertrauenswürdige Desktop-Clients und einer lokalen SQLite-Datenbank. Die Architektur bewahrt die Grenzen des gewachsenen Systems, statt eine zusätzliche abstrakte Schicht einzuführen.

1. Routen sind die HTTP-Grenze; sie validieren Eingaben, bestimmen Statuscodes und rendern HTML oder JSON.
2. Services kapseln wiederverwendbare Fach-, Integrations-, Datei-, Cache- und Renderinglogik.
3. Modelle definieren Persistenz, Beziehungen und einfache Serialisierung.
4. `app.py` ist der derzeitige Kompositionspunkt und hat bewusst dokumentierte Startseiteneffekte.
5. Rebrickable-Katalogdaten und sammlungseigene Daten bleiben getrennt.

## Systemübersicht

```mermaid
flowchart LR
  Browser[Browser: Jinja + JavaScript] --> Routes[Flask Blueprints]
  Desktop[Desktop-Client] --> Api[Authentifiziertes /api/v1]
  Api --> Routes
  Routes --> Services[Services]
  Routes --> Models[SQLAlchemy-Modelle]
  Services --> Models
  Models --> Sqlite[(SQLite)]
  Services --> Files[Dateien: Uploads, Labels, Cache]
  Services --> Remote[Rebrickable / Brickognize]
  App[app.py] --> Routes
  App --> Scheduler[APScheduler]
  Scheduler --> Services
```

## Komponenten und Verantwortlichkeiten

Alle erreichbaren HTML-Arbeitsbereiche teilen sich Navigation, Hauptbereich,
Ressourcen und Komponenten gemäß [UI-Konzept](ui-design-system.md).

| Bereich | Ort | Verantwortung |
| --- | --- | --- |
| App-Komposition | `brick_manager/app.py` | Flask-Erweiterungen, Logging, Blueprints, Startlogik und Scheduler |
| Konfiguration | `brick_manager/config.py` | Pfade, Umgebungsvariablen und Größenlimits |
| HTTP/UI | `brick_manager/routes/` | Blueprints, Eingabegrenzen, HTTP/JSON/Template-Verträge |
| Domäne/Integration | `brick_manager/services/` | Rebrickable, Brickognize, Labels, Caches, Imports und Backups |
| Persistenz | `brick_manager/models.py` | Tabellen, Beziehungen, Constraints und Serialisierung |
| Präsentation | `brick_manager/templates/`, `brick_manager/static/` | Gemeinsamer Jinja-Rahmen `base.html`, UI-Makros und zentrale Design-Komponenten; Fachansichten mit CSS und Vanilla JavaScript |
| Tests | `brick_manager/tests/`, `tests/js/` | Flask-/SQLite-Verträge und isolierte JavaScript-Checks |

Der Desktop-Client und der Zugang für Lagerplätze verwenden getrennte Bearer-Keys unter `/api/v1`. Der lokale MCP-Adapter nutzt den Lagerplatz-Blueprint auch für die Inventarauskunft pro Box. Die darin registrierten Teileboxrouten erben dessen Zugriffskontrolle. Die Absicherung der UI-Routen erfolgt beim Deployment über die Netzwerk- und Zugriffsregeln. [Lagerplatz-API und MCP](../guides/set-location-api.md)

Bei der Fachkorrektur übermittelt der MCP-Adapter einen Eintrag je Box. Der Dienst
`shelf_reorganization` prüft die Zuordnung je Teilenummer und plant Druckaufträge je Box.
Die Lagerzeilen behalten ihre individuellen Mengen und Farben.

## Persistenz und Ownership

Die dateibasierte [Quellen- und Wissensbibliothek](../reference/shared-library.md) wird mit dem
Creator geteilt. `_library/` ist ein additiver Identitäts-/Beziehungskatalog über bestehenden
Quelldateien; `_creator/` bleibt Producer-eigener Analyse-/Importbereich. Sammlungstabellen und
physische Bestände bleiben im Manager. Die aktuelle Anleitungsroute verwendet weiterhin den
vorhandenen Dateiscan. Ein gemeinsamer read-only Service/API und Modell-Downloads sind als
nächste Schritte vorgeschlagen, nicht als laufende Komponenten implementiert.

Die vollständige Tabellenreferenz steht in [Datenbankschema](../reference/database-schema.md).

- Rebrickable-Tabellen sind ersetzbare Referenzkataloge.
- `user_sets`, `user_parts`, `user_minifigures`, `user_minifigure_parts`, `part_storage`, `collection_snapshots` und `config_settings` sind sammlungseigener Zustand.
- Ein Katalogimport darf Status, Mengen, Notizen, Lagerorte und Label-Status der Sammlung nicht löschen oder überschreiben.
- Schemaänderungen an bestehenden Datenbanken benötigen eine vorwärtsgerichtete und wiederholbar sichere Migration; `db.create_all()` genügt dafür nicht.

## Start- und Hintergrundverhalten

Im optionalen Volume-Betrieb liegt `/app/data/instance` im externen lokalen
Volume `bricks-manager-database`. `docker-compose.database-volume.yml` ersetzt
nur diesen Mount; große Dateien bleiben in bestehenden Bind-Mounts. Die
Entwicklung aus `docker-compose.development.yml` liest dasselbe Volume, Code,
Anleitungen und Uploads schreibgeschützt auf Port 5001 und hält Cache/Ausgaben/Logs
getrennt in temporären Mounts. Ihre Datenbankverbindung nutzt SQLite `mode=ro`
und `query_only=ON`; Requests mit Schreibmethoden werden mit 423 abgewiesen.
Diese Konfiguration ist kein eigener Datenbestand und kein Ersatz für isolierte
Schreib-/Migrationstests. Der Standard-Compose ohne Zusatzdateien bleibt der
bisherige Bind-Mount-Betrieb; ein Bestandsumzug erfolgt ausschließlich explizit.

Beim Import von `app.py` werden vor ORM-Zugriffen die versionierten Migrationen der ausgewählten SQLite-Datenbank ausgeführt und Tabellen für neue Installationen angelegt, Lookup-Daten geladen, Blueprints registriert und ein Scheduler gestartet. Der Scheduler legt einen Backup-Job im Sechs-Stunden-Intervall sowie Jobs für fehlende Teile und Benutzer-Sets in Intervallen von sechs Stunden und 30 beziehungsweise 35 Minuten an. Deshalb importieren Routen- und Modelltests nicht die Produktiv-App, sondern verwenden `brick_manager/tests/conftest.py`.

Das ist Ist-Verhalten, keine Empfehlung für einen ungetesteten App-Factory-Umbau. Eine Änderung daran benötigt Charakterisierungstests und eine explizite Architekturentscheidung.

`READ_ONLY` überspringt Migrationen, `create_all()` und Scheduler vollständig.
Die Startprüfung verhindert dort das Erzeugen einer fehlenden Datenbank. Im
normalen Betrieb werden verwaiste Katalogläufe nur unter exklusiver Importsperre
als unterbrochen markiert; besitzt ein anderer Prozess diese Sperre, bleibt
sein Zustand erhalten. Die drei PowerShell-Einstiege und der eigenständige
Volume-Admin verwenden dieselben [dokumentierten Betriebsverträge](../guides/docker.md#sqlite-volume-und-gemeinsame-entwicklung).

## Erweiterungsregeln

| Änderung | Platzierung und Nachweis |
| --- | --- |
| Neue HTML- oder JSON-Funktion | passender Blueprint; Erfolg, Eingabefehler und fehlende Ressource testen |
| Wiederverwendbare Fachlogik | Service; externe Aufrufe am `requests`-Rand mocken |
| Neues Persistenzfeld | Modell, vorwärtsgerichtete Migration, Schema-Referenz und Migrationstest |
| Externer Vertrag | Service plus Kontrakt- und Fehlerpfadtests; keine Live-Aufrufe im Test |
| Neue Konfiguration | `Config`, `.env.example` und Konfigurationsreferenz |

Öffentliche Routen, JSON-Felder, Statuscodes, Tabellen und Persistenzformate sind Verträge. Sie werden nur mit Kompatibilitätsanalyse, Tests und aktualisierter Dokumentation geändert.

## Lagerverwaltung und Kompatibilität

Der Warehouse-Blueprint besitzt aufgabenbezogene HTML-Einstiege für Übersicht,
Einlagern, Umräumen, Boxgrößen, Fächer, Bestandserfassung und Regeln. Gemeinsame
Navigation und aufgeteilte Jinja-Inhalte bilden die Präsentationsgrenze;
der Browsercontroller initialisiert nur die auf der jeweiligen Seite vorhandenen
Formulare. Die fachlichen JSON-Endpunkte und Services bleiben gemeinsam.
Seitenwechsel übertragen Kontext über IDs statt über duplizierte Fachlogik.

Der Warehouse-Blueprint stellt physische Lagerstruktur, gezählte Inhalte und
explizit bestätigte Bewegungen bereit. Storage-, Move-, History- und
Suggestion-Services trennen physische Änderungen von historischen Empfehlungen
und setbezogenem Besitz. Details stehen im [Softwaredesign](software-design.md).

Die Browser-Schreiboperationen erfordern ein Sitzungstoken. Der dedizierte
Desktop-Bearer-Key schützt weiterhin die Teile-Endpunkte unter `/api/v1`; die Authentifizierung wird vor
der Prüfung einer mehrdeutigen Lageränderung ausgeführt. Bestehende eindeutige
unstrukturierte Legacy-Zuordnungen bleiben nutzbar; strukturierte oder mehrdeutige
Schreib-/Löschversuche werden mit 409 abgefangen. Das gilt auch bei deaktivierter
neuer Oberfläche, damit keine unsichere Schreibalternative entsteht.

Die [Lagerabnahme](../plans/storage-acceptance.md) dokumentiert automatisierte
Nachweise und die getrennten offenen Vor-Ort-Messungen.

## Schrittweise Altlastenbereinigung

Die Setpflege trennt Sammlungsliste und den eigenen Arbeitsbereich jeder
physischen Kopie. Der Set-Maintain-Blueprint stellt HTML-Navigation und
Transaktionsgrenzen bereit; `set_maintenance_service.py` kapselt das gemeinsame
Inventarlesemodell sowie die vollständige Validierung vor Mengenänderungen.
`set_navigation_service.py` begrenzt Herkunftsparameter und serverseitige
Sortierung. `set_label_service.py` kapselt native PDF-Layouts, begrenzte und
geprüfte Katalogbildabrufe mit Cache sowie atomare Dateiausgabe; HTTP und Druckstatus bleiben im
Blueprint. Die bisherigen JSON-/Einzelmengenverträge bleiben erhalten; die
neue Detailseite bestätigt Mengen und Status bewusst in einer Transaktion.
Rückkehrkontext und Client-Speicherzustände stehen im
[Softwaredesign](software-design.md#setliste-und-eigener-arbeitsbereich).

Die erste Architektur-/Usability-Welle ergänzt spezialisierte Services für
Sammlungsmengenidentität, seitenspezifische Mengenübersichten und konsistente
SQLite-Sicherungen. Routen bleiben HTTP-/Transaktionsgrenze; vorhandene
Blueprints und externe API-Verträge bleiben erhalten. Browseränderungen nutzen
weiter Vanilla JavaScript und gekapselte Speicherwarteschlangen. Details und
Grenzen stehen im [Softwaredesign](software-design.md#sammlungsstabilität-und-skalare-übersichten),
weitere priorisierte Schritte im [Verbesserungsplan](../plans/architecture-usability-improvements.md).

## Gemeinsame Sammlungsansichten

Setpflege und Fehlteile verwenden einen gemeinsamen Jinja-Filterbaustein und
`collection_filter_service.py` für Box-, Themen-, Status-, Bestands- und
Etikettenauswahl. `missing_inventory_service.py` projiziert die beiden
Mengenmodelle in gruppierte Ergebnisseiten. Die Oberfläche besitzt keine
zweite Schreiblogik: Mengen verwenden den vorhandenen typisierten Batchweg,
Warehouse-Bestände bleiben getrennt. Vertragsdetails im
[Softwaredesign](software-design.md#gemeinsame-sammlungsfilter-und-fehlteilprojektion).

## Desktop-Teilesuche

Nach der Authentifizierung kann die Teileabfrage bei lokal unbekannten Nummern
eine lesende Rebrickable-Anfrage auslösen. Die lokale Datenbank liefert alle
Antwortfelder. Die [Auflösung der BrickLink-Nummer](software-design.md#bricklink-nummern-im-desktop-katalog)
schreibt weder Katalogdaten noch Lagerzuordnungen.

Die Desktop-Teileauskunft ermittelt Kategoriefächer lesend aus Katalog und Lagerzuordnungen. Siehe [Fachvorschläge](software-design.md#fachvorschläge-für-den-desktop-client).

## Einlagern aus dem Scanner-Client

Der Scanner liest freie Boxnummern über die Desktop-API. Einlagerung und
Druckvormerkung speichert der Server gemeinsam in SQLite. Die Boxpflege liest
dieselbe Druckwarteschlange. [API-Vertrag](software-design.md#boxnummer-und-etikett-beim-einlagern)

Die Teiledetail-API liefert dem Scanner die lokal importierte Teilefamilie.
Der Client wählt den Lagervorschlag und speichert die Entscheidung zur
separaten Lagerung je Variante auf diesem Rechner. [Softwaredesign](software-design.md#teilefamilien-im-scanner)
