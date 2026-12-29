# Konfiguration und Sicherheit

Die zur Laufzeit verwendete Konfiguration liegt in `brick_manager/config.py`; `.env.example` ist die kopierbare Vorlage. Zugangsdaten gehören ausschließlich in die lokale `.env` oder in die Deployment-Umgebung, nie in Git, Logs, Tests oder Tickets.

## Umgebungsvariablen

| Variable | Zweck | Verhalten ohne Wert |
| --- | --- | --- |
| `SECRET_KEY` | Signiert Flask-Sitzungen | Entwicklungswert aus `Config`; in Produktion zwingend ersetzen |
| `REBRICKABLE_TOKEN` | Rebrickable-API-Zugang | Entwicklungswert; für echte Synchronisierung einen echten Token setzen |
| `BRICK_MANAGER_CLIENT_API_KEY` | Bearer-Key für die Teilefunktionen der Desktop-API | leer; die Desktop-API antwortet dann mit `503` |
| `BRICK_MANAGER_SET_LOCATION_API_KEY` | Eigener Bearer-Key für `/api/v1/set-locations` | Bei fehlendem Lagerplatzschlüssel ist dieser Zugang deaktiviert. Identische Schlüssel für beide APIs sperren beide Zugänge. |
| `BRICK_MANAGER_URL`, `BRICK_MANAGER_SET_LOCATION_KEY_FILE` | Serveradresse und lokale Schlüsseldatei des MCP-Adapters | Für Codex bei der Registrierung setzen. Alternativ kann der Adapter den Schlüssel aus `BRICK_MANAGER_SET_LOCATION_API_KEY` lesen. |
| `SQLALCHEMY_DATABASE_URI` | SQLite-/SQLAlchemy-Verbindung | lokaler bzw. Docker-Standardpfad |
| `FLASK_ENV`, `FLASK_DEBUG` | Flask-Umgebung | insbesondere im Docker-Compose gesetzt |
| `LOG_LEVEL` | derzeit für Betriebsumgebungen reserviert | wird von `Config` nicht ausgewertet |
| `BRICK_MANAGER_READ_ONLY` | Schreibgeschützte Entwicklung mit SQLite-URI `mode=ro` und Query-Guard | `false`; bei `true` keine Migrationen, Schemaerstellung, Scheduler oder Schreibrequests |
| `BRICK_MANAGER_REQUIRE_EXISTING_DB` | Start bei fehlender/leerer Datenbank verhindern | `false`; im Volume-Betrieb `true` |
| `BRICK_MANAGER_SQLITE_WAL` | WAL für eine lokale beschreibbare SQLite-Datei aktivieren | `false`; im lokalen Volume `true`, im Lesemodus wirkungslos |
| `BRICK_MANAGER_BACKUP_FOLDER` | Ablage fertig geprüfter SQLite-Sicherungen | `backups` neben der aktiven Datenbank; im Volume-Betrieb `/app/data/backups` als eigener Bind-Mount |

Für [Fachpläne mit mehreren Teilenummern](../guides/set-location-api.md) benötigen
Server und MCP-Adapter den Listenvertrag. Die Zugangsdaten bleiben unverändert.
Nach dem Adapterupdate eine neue MCP-Sitzung öffnen.

Die Desktop-API akzeptiert ausschließlich `Authorization: Bearer <key>`. Sie ist für einen vertrauenswürdigen Client im privaten Netz gedacht. Für nicht-lokale Bereitstellung sind HTTPS, Firewall- und Zugriffsschutz erforderlich.

Der Scanner verwendet denselben Schlüssel für den
[Boxnummernvorschlag und die Druckvormerkung](../architecture/software-design.md#boxnummer-und-etikett-beim-einlagern).
Beide Funktionen benötigen den zugehörigen Serverstand.

## Laufzeitpfade

| Umgebung | Datenbank | Weitere Laufzeitdaten |
| --- | --- | --- |
| Lokal | `brick_manager/instance/brick_manager.db` | Uploads, Ausgabe, Logs und Cache unter `brick_manager/`; Bauanleitungen unter `data/instructions/` |
| Docker | `/app/data/instance/brick_manager.db` | `/app/data/{uploads,output,cache,logs,instructions}` |

`Config` legt diese Verzeichnisse beim Import an. Uploads dürfen maximal 16 MiB groß sein; erlaubte Endungen sind `png`, `jpg`, `jpeg`, `gif` sowie das historische Kompatibilitätsformat `gi`.

`data/instructions/` dient zusätzlich als gemeinsame Quellenablage für Referenzmodelle des
Brick Creation Creator. Bestehende PDFs bleiben direkt im Setordner, Modelle liegen unter
`models/<variante>/`, Analysen unter `analysis/`. Manifest und Musterkatalog stehen unter
`_creator/`. Dies erweitert die Dateiablage, nicht die erlaubten Formate der Brick-Manager-
Downloadroute. Details und Sicherungsgrenzen: [zentrale Bibliothek](../guides/reference-library.md).

Setetiketten verwenden `OUTPUT_FOLDER` für PDFs und `CACHE_FOLDER/set_labels/`
für geprüfte, anhand der Bildadresse gehashte PNG-Bilder. Es sind keine
zusätzlichen Umgebungsvariablen, Konverter oder Vorlagendateien nötig.
Abrufgrenzen und erlaubte Bildhosts stehen im
[Softwaredesign](../architecture/software-design.md#pdf-setetiketten).

## Sichere Inbetriebnahme

1. `.env.example` nach `.env` kopieren und `SECRET_KEY` sowie bei Bedarf die API-Keys durch zufällige Werte ersetzen.
2. Den SQLite-Pfad auf persistente Speicherung prüfen, bevor produktive Daten eingegeben werden.
3. Für externe Synchronisierung Tokens erst nach dem lokalen Start setzen und nie in Screenshots übernehmen.
4. Vor Backup, Restore, Datenimport oder Live-Synchronisierung die jeweiligen Betriebsfolgen prüfen.

## SQLite-Startfehler

Bei `unable to open database file` zuerst `SQLALCHEMY_DATABASE_URI` in der Shell und in `.env` prüfen. Relative SQLite-Pfade wie `sqlite:///data/instance/brick_manager.db` beziehen sich auf das Flask-Instanzverzeichnis, nicht auf das Repository. Das dadurch adressierte Unterverzeichnis existiert normalerweise nicht. Ohne Override verwendet `Config` die oben aufgeführten Standardpfade. Für Docker und den Devcontainer mit `/app/data` lautet der absolute URI `sqlite:////app/data/instance/brick_manager.db`. Vor einer Pfadänderung prüfen, welche vorhandene Datenbank die Sammlung enthält; keine Datenbank löschen oder durch eine leere ersetzen.

Die Flask-CLI lädt `.env` nur mit installiertem `python-dotenv`; andernfalls erscheint ein Hinweis und die Datei wird ignoriert. Ohne diese optionale Abhängigkeit lässt sich der vorhandene Datenbankpfad im Devcontainer explizit verwenden:

```bash
SQLALCHEMY_DATABASE_URI=sqlite:////app/data/instance/brick_manager.db poetry run flask --app brick_manager/app.py run
```

## Lagerverwaltung

Benutzung: [Lageranleitung](../guides/warehouse.md).

`WAREHOUSE_ENABLED` ist standardmäßig `true`, auch wenn die Umgebungsvariable fehlt.
`false`, `0` oder `no` deaktivieren
Lageransicht und neue Endpunkte mit 404; bereits strukturierte Bestände bleiben
auch dann gegen ungeeignete Legacy-Schreibzugriffe geschützt. Dies ist keine
Datenrückmigration.

Die Browser-Lagerrouten verwenden ein sitzungsgebundenes CSRF-Token und
`X-CSRF-Token`. `WTF_CSRF_ENABLED=False` ist ausschließlich für isolierte Tests
vorgesehen. Die bestehende `SECRET_KEY`- und Zugriffsabsicherung bleibt erforderlich.

Nicht geheime Einstellungen liegen unter `warehouse.*` in `config_settings`:
`max_known_sets=2`, `min_age_years=10`, `catalog_max_age_days=90` sowie
`planning_reviewed` und die zugehörige Plan-/Katalogsignatur. Geprüfte Leerliste
und ungeprüft unbekannter Bedarf bleiben unterschiedlich. Kategorieziele und
Präferenzen liegen in relationalen Tabellen, nicht in Tokenfeldern.

## Produktivdatenbank

Der Nutzer hat ausdrücklich bestätigt: `data/instance/brick_manager.db` unter
`/workspaces/Brick_Manager` ist die echte Produktivsammlung. Der Alias
`/app/data/instance/brick_manager.db` verweist auf dieselbe Datei. Die aktuelle
lokale Anwendungskonfiguration verwendet diese Sammlung. Der eigentliche Server
läuft laut Nutzer anderswo; ein hier gestarteter Flask-Prozess ist davon zu
unterscheiden. Diese Laufzeittrennung macht die hier verfügbaren Live-Daten
nicht zu Testdaten. Frühere Bezeichnungen als
Entwicklungsdatenbank waren falsch; localhost oder ein Flask-Entwicklungsserver
ändern die Einstufung der Daten nicht.

Keine Migrationen, schreibenden Prüfungen oder Anwendungsstarts/-neustarts gegen
diese Datei ohne gesonderten ausdrücklichen Auftrag für den Produktionsbetrieb.
Der Anwendungsstart führt Migrationen aus und kann Hintergrundjobs aktivieren.
Tests verwenden isolierte temporäre Datenbanken; realistische Messungen und
Migrationstests verwenden eine wegwerfbare Kopie. Produktionsinspektion erfolgt
über SQLite `mode=ro` und nach Möglichkeit `PRAGMA query_only=ON`.

## Geplante SQLite-Sicherungen

### Laufende Datenbank und Dateisynchronisierung

Eine Dateisynchronisierung des laufenden Datenbankordners ist keine
SQLite-konsistente Sicherung. Datenbank und Rollback-Journal beziehungsweise
WAL können getrennt übertragen werden. Beim Vorfall vom 11. Dezember 2026 war
die zunächst synchronisierte Hauptdatei älter als das zugehörige Journal; erst
nach vollständigem Sync war eine konsistente Kopie prüfbar. Dies belegt die
Gefahr einer gemischten lokalen Kopie, nicht automatisch einen Schaden der
Originaldatei auf dem Server.

Wenn OneDrive organisatorisch aktiv bleiben muss, soll die aktive Datenbank
außerhalb seines Verzeichnisbaums liegen. Nur vollständig erzeugte und geprüfte
Sicherungen werden in den synchronisierten Ordner veröffentlicht. Das gilt auch
für die Datenverzeichnisse eines vorgeschlagenen PostgreSQL-Dienstes. Der
Standard-Compose verwendet weiterhin `./data/instance`; das optionale
[Volume-Profil](../guides/docker.md#sqlite-volume-und-gemeinsame-entwicklung)
und die Start-/Umzugsskripte sind implementiert. Die Umstellung auf dem
Produktionsserver bleibt ein ausdrücklicher Bedienerschritt. Ein Wechsel des Mounts ohne explizite Übernahme und
Prüfung der vorhandenen Sammlung würde eine leere Datenbank bereitstellen und
ist keine sichere Umstellung.

Für eine Incident-Prüfung bei gestopptem Server das zusammengehörige Dateipaar
unverändert sichern. Ein Journal nicht manuell löschen. Muss eine Kopie aus
einem aktiven Sync-Ordner stammen, Dateimenge und Prüfsummen vor/nach der Kopie
vergleichen und SQLite-Recovery ausschließlich auf einer separaten Kopie
ausführen. Gleiche Prüfsummen während der Kopie beweisen nur eine unveränderte
Übertragung; die zeitliche Zusammengehörigkeit der Dateien muss zusätzlich
über Integrität und fachliche Vergleiche geprüft werden. Keine Reparatur oder
Wiederherstellung der Produktion aus einer fehlgeschlagenen Prüffassung.

Grundlagen: [SQLite-Sicherungs-API](https://www.sqlite.org/backup.html),
[Rollback-Journal und Sperren](https://www.sqlite.org/lockingv3.html).

Der vorhandene Sechs-Stunden-Job sichert die tatsächliche, von Flask aufgelöste
SQLite-Datei über die SQLite-Backup-API einschließlich bestätigter WAL-Daten.

Die Sicherung entsteht zuerst lokal neben der aktiven Datei in einem temporären
Arbeitsordner. Nach `integrity_check`, vollständiger Übertragung und SHA-256-Vergleich
wird sie atomar unter dem endgültigen Namen im Backup-Ziel veröffentlicht. Bei
Fehlern bleibt kein scheinbar fertiger Snapshot zurück. Der Lesemodus startet
keinen Sicherungsjob. Aufbewahrung: weiterhin sieben Tage für die eigenen
geplanten Backup-Namen; die einmalige Umzugssicherung wird dadurch nicht entfernt.
Relative SQLite-URLs werden nicht relativ zum Prozessverzeichnis interpretiert.
Nicht dateibasierte/in-memory oder Nicht-SQLite-Konfigurationen werden für diesen
Job übersprungen. Quelle und Laufzeit werden dabei nicht automatisch umgestellt.

Neue geplante Dateien heißen
`brick_manager_YYYYMMDD_HHMMSS_microseconds_uuid.backup.db` im benachbarten
`backups`-Verzeichnis. Rotation nach erfolgreicher Sicherung entfernt nur eigene
reguläre Dateien mit mehr als sieben Tagen Alter. Alte geplante Dateinamen ohne
UUID werden ebenfalls erkannt; fremde/manuelle Sicherungen und Symlinks bleiben
erhalten. Fehler werden protokolliert, ein fehlgeschlagenes Backup löst keine
Rotation aus. Keine Wiederherstellung und kein automatischer Produktions-Rollout
sind Teil dieser Änderung.

## BrickLink-Suche im Desktop-Client

Mit gültigem `REBRICKABLE_TOKEN` sendet der Server lokal unbekannte Teilenummern
zur [Zuordnung](../architecture/software-design.md#bricklink-nummern-im-desktop-katalog)
an Rebrickable. Pro Suche erfolgt höchstens eine Anfrage mit drei Sekunden
Verbindungs- und Lesetimeout. Ohne Token oder mit dem Vorgabewert `test-token`
funktionieren lokale Treffer und hinterlegte Offline-Zuordnungen weiterhin.

Die authentifizierte Desktop-Teileauskunft liefert Fachvorschläge über den vorhandenen Client-Schlüssel. Weitere Einstellungen sind dafür nicht erforderlich.

Für Teilefamilien nutzt die Desktop-API den vorhandenen Katalogimport,
den vorhandenen Client-Schlüssel und dieselbe Scanner-Zuweisung.
[API-Felder für Teilefamilien](../architecture/software-design.md#teilefamilien-im-scanner)
