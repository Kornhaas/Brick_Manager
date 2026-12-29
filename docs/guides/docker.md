# Docker-Betrieb

`docker-compose.yml` startet den Container `bricks-manager` mit persistenten Host-Verzeichnissen unter `data/`. Der Dienst veröffentlicht Port `5000` und verwendet einen Healthcheck auf `/health`.

Der Healthcheck liest eine Zeile aus `user_sets` (auch eine leere Tabelle ist
gesund). Ein nicht lesbarer Datenbankbestand liefert HTTP 500 statt eines
erfolgreichen Verbindungschecks. Er prüft weder alle Tabellen noch die komplette
Datenbankintegrität. Bei `disk I/O error` sind Dateizugriff, Mount und zugehörige
SQLite-Journaldateien zu untersuchen; ein erfolgreicher Prozessstart allein
belegt keine lesbare Sammlung.

Das veröffentlichte Image enthält die Quellcode-Lizenz unter `/app/LICENSE`.
Der Docker-Workflow prüft neben dem Gesundheitsendpunkt auch diesen
MIT-Lizenzhinweis im gestarteten Testcontainer.

## Start

Für die vorhandene Sammlung mit OneDrive bitte den folgenden Volume-Ablauf
verwenden. Der allgemeine Start weiter unten verwendet weiterhin den bisherigen
Bind-Mount; er führt keinen Bestandsumzug aus.

## SQLite-Volume und gemeinsame Entwicklung

Die aktive SQLite-Datei liegt im lokalen Docker-Volume **`bricks-manager-database`**.
Der rund 250 GB große übrige Datenbestand bleibt in den bisherigen Verzeichnissen;
Anleitungen und Uploads werden eingebunden, nicht kopiert. Ein zweiter Container
liest dieselbe Datenbank und dieselben Dateien schreibgeschützt. OneDrive kann
weiterlaufen. Die Datenbank selbst wird im Betrieb nicht mehr synchronisiert;
nur abgeschlossene, geprüfte Backups landen unter `data/backups`.

Das Volume muss auf demselben Docker-Host liegen wie beide Container. Eine aktive
SQLite-Datei nicht per OneDrive/SMB zwischen Rechnern teilen. Der Entwickler kann
den Code weiterhin im bisherigen Ordner bearbeiten; die Vorschau läuft auf dem
Server und lädt den dort angekommenen Quellstand. Produktionscode bleibt im Image.

### Einmalig auf dem Server umziehen

Die folgenden Befehle auf dem Docker-Server ausführen (hier `192.168.178.40`),
nachdem der aktualisierte `main`-Quellstand und das zugehörige Image bereitstehen.
Die Umzugssicherung benötigt nur Platz für die Datenbank und temporäre Prüfkopien,
keine zweite Kopie des gesamten `data`-Ordners.

1. `bricks-manager-app` stoppen. OneDrive darf aktiv bleiben; warten, bis
   `data/instance/brick_manager.db` und vorhandene Journaldateien vollständig
   synchronisiert sind. Keine Journaldatei löschen und keine alte Datenbank
   zurückspielen.
2. PowerShell im Repository öffnen und einmalig ausführen:

   ```powershell
   Set-Location "C:\Users\Holge\OneDrive\python\Brick_Manager"
   .\scripts\Initialize-BrickManagerDatabase.ps1 -SyncCompleted
   ```

   Der Schalter bestätigt den vorherigen Bedienerschritt. Das Skript verweigert
   einen laufenden Produktionscontainer oder erkannten Writer auf dem Quellordner,
   erzeugt das externe Volume und ruft ausschließlich das Volume-Admin auf.
   Die Quelle wird schreibgeschützt eingebunden. SQLite-Recovery läuft nur auf
   einer Kopie. Integrität, sämtliche Tabellen und Quell-Prüfsummen werden geprüft;
   eine eigene Sicherung wird vor dem Start unter `data/backups` angelegt. Ein
   bestehendes Ziel wird niemals überschrieben. Bei Fehlern nicht mit einer
   leeren Datenbank weiterstarten; Meldung und unveränderte Quelle aufbewahren.
3. Nach erfolgreicher Initialisierung starten:

   ```powershell
   .\scripts\Start-BrickManager.ps1
   ```

   Das Skript prüft zuerst das vorhandene Volume inklusive Initialisierungsmarker,
   startet danach ausschließlich die Produktion und prüft `/health` auf Port 5000.
   WAL wird nur im lokalen beschreibbaren Volume aktiviert. Unterbrochene alte
   Katalogläufe werden unter Importsperre als fehlgeschlagen gekennzeichnet;
   Sammlung, Mengen, Status und Etiketten werden dadurch nicht zurückgesetzt.

Die alte Quelldatei bleibt als Rückfallstand liegen. Nach produktiven Änderungen
ist sie kein aktueller Ersatz für das Volume. Ein Rückwechsel braucht eine frische
konsistente Sicherung des Volumes; die alte Datei nicht einfach wieder einbinden.
`docker compose down -v` ist kein Wartungsschritt für Sammlungsdaten. Das Volume
ist bewusst extern und wird nicht automatisch neu als leere Sammlung angelegt.

### Dein bisheriges Startskript ersetzen

Nach dem einmaligen Umzug genügt als Inhalt deines bisherigen PowerShell-Skripts:

```powershell
& "C:\Users\Holge\OneDrive\python\Brick_Manager\scripts\Start-BrickManager.ps1" -ImageTag main
```

Es lädt weiterhin das aktuelle Image, bricht aber auch bei fehlgeschlagenen
nativen Docker-Kommandos ab. Ein fehlgeschlagener Vorabcheck verhindert `up`.
Die Gesundheitsprüfung läuft mit einer tatsächlichen Frist von standardmäßig
120 Sekunden. Beim Fehler werden die letzten Containerlogs angezeigt.

Die verwendeten Compose-Dateien sind `docker-compose.yml`,
`docker-compose.database-volume.yml` und `docker-compose.development.yml`.
Das Skript entfernt keine anderen Container und startet die Entwicklung nicht
nebenbei. Die übrigen Daten-Mounts bleiben erhalten.

### Entwicklung mit demselben großen Bestand

Auf dem Server nach erfolgreichem Produktionsstart:

```powershell
.\scripts\Start-BrickManagerDevelopment.ps1
```

Die Vorschau ist unter `http://192.168.178.40:5001` erreichbar, die Produktion
weiterhin unter Port 5000. Der Entwicklungscontainer bindet `brick_manager/` aus
dem synchronisierten Repository ein. Nach Python-Änderungen dasselbe Skript
erneut ausführen; es erstellt nur den Entwicklungscontainer neu. Änderungen in
Vorlagen/statischen Dateien können unmittelbar sichtbar sein. Ein in OneDrive
noch nicht angekommener Codezustand kann dort noch nicht getestet werden.

Der Entwicklungsmodus ist sichtbar gekennzeichnet, öffnet SQLite mit `mode=ro`
und `query_only=ON`, überspringt Migrationen/Tabellenerzeugung/Scheduler und
antwortet auf Schreibrequests mit 423. Datenbank, Code, Anleitungen und Uploads
sind zusätzlich schreibgeschützt gemountet. Cache/Ausgaben/Logs liegen temporär
getrennt; beim Neuerstellen gehen nur diese Entwicklungsartefakte verloren.
Produktive API-Schlüssel werden nicht per Containerumgebung übernommen.

Schreibende Funktionen und Schemaänderungen bleiben Aufgaben der isolierten
[Testsuite](testing.md). Eine neue Spalte kann die Vorschau erst lesen, wenn der
freigegebene Produktionsstand sie besitzt; Entwicklung führt diese Migration
nicht heimlich aus. Es wird keine zweite vollständige Sammlung oder Anleitungs-
ablage gepflegt. Für größere Testdaten dürfen gezielte, wegwerfbare Kopien verwendet
werden, niemals die aktive Sammlung beschreibbar an die Entwicklung hängen.

### Backups und Wiederherstellung

Geplante Sicherungen entstehen weiterhin alle sechs Stunden über die SQLite-
Backup-API. Zuerst wird lokal ein einzelner Snapshot erzeugt und geprüft, dann
unter einem temporären Namen ins Backup-Ziel übertragen und per Prüfsumme geprüft.
Erst danach erscheint der endgültige `.backup.db`-Name. Nur eigene geplante
Backup-Namen unterliegen der siebentägigen Aufbewahrung; die einmalige
`before-volume-start-...db`-Sicherung bleibt separat erhalten. Dies sichert die
Datenbank, nicht erneut alle 250 GB Dateien.

Eine Wiederherstellung wird bei gestoppter Produktion und Entwicklung auf einem
separaten Prüfziel durchgeführt. Erst Integrität und Sammlung prüfen; das
vorhandene Volume wird vom Initialisierungsskript grundsätzlich nicht ersetzt.
Produktive Wiederherstellung und Volume-Löschen sind eigenständige Operationen,
keine automatischen Fehlerbehebungen des Startskripts.

### Allgemeiner bisheriger Start

```powershell
Copy-Item .env.example .env
# .env mit sicheren Werten ergänzen
docker compose up -d
docker compose ps
```

Alternativ richtet `make setup` die lokale `.env`-Vorlage und Datenordner ein und startet anschließend den Stack.

## Persistente Daten

| Host-Pfad | Container-Pfad | Inhalt |
| --- | --- | --- |
| `data/instance` | `/app/data/instance` | SQLite-Datenbank |
| `data/uploads` | `/app/data/uploads` | Uploads |
| `data/output` | `/app/data/output` | Labels und Exporte |
| `data/cache` | `/app/data/cache` | Cache |
| `data/logs` | `/app/data/logs` | Logs |
| `data/instructions` | `/app/data/instructions` | Bauanleitungen |

Diese Verzeichnisse vor Update, Umzug oder Wiederherstellung sichern. Ein Container-Neustart ersetzt keine geprüfte Datenbanksicherung.

## Build und Veröffentlichung auf GitHub

Ein Push auf `main` startet `.github/workflows/docker-image.yml`. Zuerst läuft
die Python-Testsuite, danach entstehen die Images für `linux/amd64` und
`linux/arm64`. Der Workflow veröffentlicht `docker.io/kornhaas/bricks_manager`
mit den Tags `main` und `latest`, startet einen wegwerfbaren Testcontainer ohne
Produktivvolume, prüft `/health` und führt den Security-Scan aus.

Ein erfolgreicher Release-Nachweis umfasst den vollständig abgeschlossenen
Workflow für den tatsächlich gepushten Commit, nicht nur einen gestarteten Build.

Die Test-/Pylint-Jobs installieren Projektabhängigkeiten in eine eigene `.venv`
mit `virtualenvs.create=true` und `virtualenvs.in-project=true`. Poetry selbst
bleibt in der Werkzeugumgebung. Damit ersetzt ein paralleles Downgrade von
`distlib` im Projekt nicht während der Installation ein von Poetry verwendetes
Modul. Der Docker-Builder isoliert Poetry bereits separat unter `/opt/poetry`.
Dies entspricht Poetries [Hinweisen zur Umgebungsisolation](https://python-poetry.org/docs/#installation).

Mit angemeldeter GitHub-CLI lässt sich der Lauf beobachten:

```powershell
gh run list --repo Kornhaas/Brick_Manager --workflow docker-image.yml --branch main
gh run watch <run-id> --repo Kornhaas/Brick_Manager --exit-status
```

Der Job „Deploy“ erzeugt derzeit ausschließlich eine Bereitstellungsmitteilung.
Er aktualisiert keinen laufenden Produktionsserver. Ein echtes Serverupdate
bleibt ein gesonderter Auftrag; der App-Start kann Migrationen und Jobs auslösen.

## Sicherheitsupdates des Images

Beide Docker-Stufen aktualisieren geerbte Alpine-Pakete mit `apk upgrade`.
CI zieht das Basisimage neu (`pull: true`) und verwendet für die benannte
`runtime`-Stufe keinen Layer-Cache. Dadurch bleiben verfügbare Paketkorrekturen
nicht in einem alten Installationslayer hängen. Für denselben lokalen Ablauf:

```powershell
docker build --pull --no-cache-filter runtime -t brick-manager:review .
```

Trivy behandelt alle Schweregrade einschließlich noch nicht behebbarer Befunde
als Workflowfehler. Der Scan prüft das gerade veröffentlichte Image anhand
seines Digests. Auch nach einem Fehler zeigt der folgende Schritt die Paketbefunde
aus dem SARIF-Bericht mit Schweregrad, Kennung, Paket, installierter Version und
verfügbarer Korrektur. `no fix listed` bedeutet, dass Trivy keine korrigierte
Version angibt. Andere Treffer erscheinen ohne Fundtext, damit Geheimnisse nicht
im Jobprotokoll stehen. GitHub erhält weiterhin den vollständigen SARIF-Bericht.
Bei fehlender Datei die Fehlermeldung im vorangegangenen Scan-Schritt prüfen.
Der Scan findet derzeit **nach** dem Registry-Push statt: Er verhindert eine
erfolgreiche Pipeline/Bereitstellungsmitteilung, aber nicht die vorangehende
Image-Veröffentlichung. Ein Scan vor der Veröffentlichung ist ein weiterer
Planungspunkt. Für den Befundstand vom 22. November 2026 wurden krb5-libs,
libcrypto3, libssl3 und zlib aktualisiert; neue Advisories erfordern neue Builds.

## Weitere Betriebshinweise

- Der optionale Nginx-Dienst läuft nur mit dem Profil `production`; seine referenzierte Nginx-Konfiguration muss vor Aktivierung bereitgestellt werden.
- Die Compose-Defaults für Tokens und `SECRET_KEY` sind nur Platzhalter. In Produktion zwingend durch eigene Werte ersetzen.
- Live-Synchronisierung und Wiederherstellung sind zustandsverändernde Vorgänge und werden nicht als Routine-Healthcheck ausgeführt.

## Etikettenlayout auf PlexServer (27.12.2026)

Das lokale Image `brick-manager-instructions:etiketten-20261227-01` übernimmt
`brick-manager-instructions:vollbogen-20261227-01` und ersetzt den Etikettendienst
aus Commit `422e2f2`. Die vorhandene Compose-Dateiliste für das Projekt
`brick_manager` einschließlich des Vollbogen-Overrides und der bisherigen
Umgebung beibehalten. Als letzte Datei `etiketten-20261227-01/local.yml`
aus dem Brick-Control-Center-Verzeichnis ergänzen. Nur den Dienst
`bricks-manager` aktualisieren und Health sowie einen PDF-Download prüfen.
Für eine Rückkehr zum vorherigen Layout nur das letzte Override weglassen.
Die Druckwarteschlange bleibt im Datenbankvolume erhalten.

### Farbige Teileboxetiketten auf PlexServer

Das Image `brick-manager-instructions:farbetiketten-5e5ea68` baut auf
`brick-manager-instructions:nextbox-874c088` auf und übernimmt die vier
Etikettenmodule aus Commit `5e5ea68` unter Beibehaltung der lokalen
Scanner-Erweiterung. Das Compose-Projekt verwendet die bisherige Dateiliste
mit `farbetiketten-5e5ea68/local.yml` als letztem Override im
Brick-Control-Center-Verzeichnis. Zur Kontrolle nach der Umschaltung einen
kleinen Bogen über die Boxpflege herunterladen und die vollständige Adresse
prüfen. Für einen Rollback das vorherige Profil aus `previous-profile.yml`
wiederherstellen und den Dienst mit der vorherigen Compose-Dateiliste starten.
