# Setboxen und Teilefächer per API und Codex verwalten

Bei Sets bezeichnet eine Boxnummer genau eine physische Setkopie. Suche bei einem Foto mit unleserlicher Boxnummer zuerst nach der Setnummer. Gibt es mehrere Kopien, kläre die Boxnummer vor der Vorschau. Position 1 liegt ganz unten.

## Einrichten

Brick Manager stellt die API im Produktionscontainer bereit. Der MCP-Server läuft auf dem Codex-Rechner und ruft sie über HTTP(S) auf. Beide verwenden denselben eigens für Lagerplätze vergebenen Schlüssel. Die Berechtigung gilt für Lesen, Vorschau und Übernahme.

1. Übertrage die private Schlüsseldatei vom Codex-Rechner sicher auf den Docker-Server. Der Windows-Pfad auf beiden Rechnern lautet `%LOCALAPPDATA%\BrickManager\credentials\set-locations.key` im Profil des jeweiligen Benutzers. Beschränke den Dateizugriff auf diesen Benutzer und die Systemverwaltung. Verwende für den Transport eine geschützte Verbindung, etwa die Laufwerksumleitung einer eigenen Remotedesktop-Sitzung.
2. Starte die aktualisierte Version auf dem Server mit `scripts/Start-BrickManager.ps1`. Das Skript übergibt den Schlüssel aus der Datei an Compose. Eine bereits gesetzte Umgebungsvariable `BRICK_MANAGER_SET_LOCATION_API_KEY` hat Vorrang. Beim Start legt die Migration die Tabelle für Vorschau und Protokoll an. Für die Entwicklung auf Port 5001 bleibt der Schreibschutz aktiv.
3. Codex startet den lokalen Adapter über `uv run --locked --script`. Auf diesem Arbeitsplatz ist er als `brick-manager` registriert. Neue Codex-Sitzungen laden die Konfiguration. Zum Einrichten eines weiteren Windows-Arbeitsplatzes im Repository folgende Befehle verwenden:

   ```powershell
   $adapter = (Resolve-Path .\mcp_server\set_locations.py).Path
   $keyPath = Join-Path $env:LOCALAPPDATA 'BrickManager\credentials\set-locations.key'
   codex mcp add brick-manager --env BRICK_MANAGER_URL=http://192.168.178.40:5000 --env "BRICK_MANAGER_SET_LOCATION_KEY_FILE=$keyPath" -- uv run --locked --script $adapter
   codex mcp get brick-manager
   ```

   Für die ausdrückliche Freigabe der Übernahme in Codex dient dieser Eintrag in der Benutzerkonfiguration:

   ```toml
   [mcp_servers.brick-manager.tools.apply_set_locations]
   approval_mode = "prompt"

   [mcp_servers.brick-manager.tools.apply_shelf_reorganization]
   approval_mode = "prompt"

   [mcp_servers.brick-manager.tools.queue_box_labels]
   approval_mode = "prompt"
   ```

   Die HTTP-Adresse gilt für das vertraute private Netz. Nutze HTTPS für Zugriffe über andere Netze. Für einen Schlüsselwechsel die Dateien auf den beteiligten Rechnern ersetzen und den Produktionscontainer über das Startskript aktualisieren.

## Eine Änderung durchführen

Bitte Codex beispielsweise: „Zeig mir die Boxen in Turm 28 und bereite den Tausch der Positionen 2 und 3 vor.“ Codex soll zunächst die betroffenen Boxnummern und Setnummern mit altem und neuem Platz zeigen. Prüfe die Zuordnung vor der Freigabe. Bei einem Konflikt wird eine neue Vorschau aus dem aktuellen Bestand erstellt.

| MCP-Werkzeug | API | Verhalten |
|---|---|---|
| `list_set_locations` | `GET /api/v1/set-locations` | Filter `box_id`, `set_num`, `tower`; über `next_offset` weiterblättern. Freitext und unzugeordnete Boxen haben keine numerischen Koordinaten. |
| `preview_set_locations` | `POST /api/v1/set-locations/preview` | Erwartet `changes` mit 1–500 Boxen. Pro Box sind `box_id`, `tower` und `position` erforderlich. Eine optionale `set_num` prüft die Identität zusätzlich. Speichert einen 24 Stunden gültigen Plan und liefert `plan_id` sowie die alten und neuen Plätze. |
| `apply_set_locations` | `POST /api/v1/set-locations/apply` | Erwartet genau die `plan_id` und `confirmed: true`. Prüft Boxen und Belegung erneut und speichert alle Änderungen samt Beleg in einer Transaktion. Eine Wiederholung liefert den ursprünglichen Beleg. |
| `reconcile_set_tower` | `POST /api/v1/set-locations/reconcile` | Vergleicht bis zu 500 abgelesene Etiketten mit der Sammlung und liefert die gespeicherte Turmbelegung von unten nach oben. |
| `get_set_box_info` | `GET /api/v1/set-locations/boxes/<box_id>` | Liefert Setnummer, Status, Platz und die fehlenden Stückzahlen getrennt als `missing_parts.main` und `missing_parts.spare`. |
| `get_part_box_info` | `GET /api/v1/set-locations/part-boxes/<unit_id>` | Zeigt die direkt zugeordneten Teile nach Teilenummer und Farbe sowie die IDs untergeordneter Fächer. |
| `reconcile_part_box` | `POST /api/v1/set-locations/part-boxes/<unit_id>/reconcile` | Vergleicht bis zu 500 gezählte Teile- und Farbkombinationen mit dem gespeicherten Bestand. |

Ein Tausch ist möglich, wenn beide Boxen im selben Plan stehen. Neue Doppelbelegungen ergeben einen Konflikt, bestehende geteilte Plätze andernorts dürfen bestehen bleiben. Historische Freitextplätze werden im Original angezeigt. Prüfe solche Angaben anhand des Fotos, weil sich daraus keine zuverlässige numerische Belegung ableiten lässt.

Die API verlangt `Authorization: Bearer <Lagerplatzschlüssel>`. HTTP 401 bedeutet fehlender/falscher Schlüssel, 503 kann auch auf fehlende oder identische Schlüssel hinweisen. HTTP 400 bezeichnet ungültige Eingaben, 404 eine unbekannte Box oder einen unbekannten Plan, 409 einen Konflikt und 410 einen abgelaufenen Plan. Eine produktive Korrektur lässt sich bei Bedarf mit einem neuen Plan zurücknehmen, dessen Ziele die protokollierten alten Plätze sind, sofern diese numerisch und verfügbar sind.

## Einen Turm mit einem Foto vergleichen

Übergebe für jedes sichtbare Etikett die von unten gezählte Position und die lesbare Box- oder Setnummer. Zwei Etiketten am selben Fach erhalten dieselbe Position.

```json
{"tower":28,"observations":[{"position":4,"box_id":479,"set_num":"60360-1"},{"position":4,"box_id":480,"set_num":"60333-1"}]}
```

`stored` enthält den gesamten gespeicherten Turm, `shared_positions` seine mehrfach belegten Plätze. Eine leere Beobachtungsliste liefert die Belegung zur Durchsicht. Nur eine sammlungsweit eindeutige Setnummer identifiziert eine Box. Bei mehreren Kopien enthält `box_ids` die Kandidaten. Ungelesene Boxen bleiben unter `unobserved_box_ids` sichtbar. Bei offenen Identitäten oder Belegungskonflikten bleibt `changes` leer. Eindeutige Umzüge können über die bestehende Vorschau geprüft und bestätigt werden.

Die Setboxauskunft zählt pro physischer Kopie auch die Fehlteile ihrer Minifiguren. Jede Gruppe liefert unter `quantity` die fehlende Stückzahl und unter `items` die betroffenen Inventarzeilen. Bei versiegelten Sets sind beide Gruppen leer. Bei einer Box ohne erfasste Teileliste gilt `inventory_recorded: false`; ihr tatsächlicher Inhalt ist offen.

## Eine Teilebox nachzählen

`get_part_box_info` liest über GET `/api/v1/set-locations/part-boxes/<unit_id>` die
direkt zugeordneten Teile je Farbe. `reconcile_part_box` prüft bis zu 500 Zählungen
über POST auf demselben Pfad mit dem Zusatz `/reconcile`.

Verwende die Lager-ID für einen Behälter oder ein einzelnes Fach. Für ältere Bestandszeilen ohne Lager-ID nutze `legacy` anstelle von `<unit_id>` und übergib `location`, `level` und `box` als exakte URL-Parameter. Der MCP-Adapter nimmt die drei Angaben direkt entgegen. Die Abfrage enthält den unmittelbar zugeordneten Bestand. Untergeordnete Fächer sind über `child_units` einzeln abfragbar.

```json
{"observations":[{"part_num":"3001","color_id":0,"quantity":5}]}
```

Jede Kombination aus Teilenummer und Farbe erhält eine gezählte Stückzahl. Eine unbekannte Farbe wird als `null` angegeben. Bei vollständig bekannten Mengen zeigt `difference` die gezählte Menge abzüglich des gespeicherten Bestands. Enthält eine Kombination Bestandszeilen ohne Mengenangabe, bleibt ihre Gesamtmenge offen. Weitere gespeicherte Kombinationen stehen unter `unobserved`. Diese Abfragen lesen ausschließlich. Der bestehende Entwicklungsmodus mit HTTP-Schreibschutz sperrt auch lesende POST-Anfragen.


## Teilefach per Foto neu zuordnen

Codex liest nur das gewünschte Fach im Foto. Unlesbare Nummern vor dem Plan klären.
Das Bild bleibt außerhalb der Brick-Manager-API. Alle vier POST-Aufrufe nutzen den
bestehenden Bearer-Zugang unter `/api/v1/set-locations/part-boxes/shelf`.

1. `preview_shelf_reorganization` (`/preview`) erhält die **vollständige** Belegung.
   Beispiel für ein Fach mit genau einer Box
   `{"location":"2","level":"4","boxes":[{"box":"10","part_num":"2744"}],"queue_labels":true}`.
   Pro Fach sind 1 bis 500 eindeutige Boxen erlaubt. `part_num` ist eine exakte
   Katalognummer oder eine Liste mit 1 bis 500 eindeutigen Nummern, etwa
   `{"box":"8","part_num":["10884","30239"]}`. Jede Nummer darf nur einer
   Zielbox zugeordnet sein. Jede Box wird nur einmal vorgemerkt.
   Keine Lager-IDs oder physischen Stapel. Alle Farben
   eines Teils bleiben zusammen. Andere Fächer werden weder durchsucht noch geleert.
2. Alle Änderungen und entfallenden Vormerkungen prüfen. Bei `after: null` wird nur
   die Adresse entfernt. Neue Einträge haben unbekannte Menge und Farbe.
   Erst nach ausdrücklicher Zustimmung `apply_shelf_reorganization` (`/apply`)
   mit `plan_id` und `confirmed: true` aufrufen. Bei geänderten Daten oder nach
   24 Stunden neu planen. Wiederholung liefert denselben Beleg.
3. Alternativ nur vorhandene Boxen mit `queue_box_labels` (`/labels`) vormerken,
   etwa `{"location":"2","level":"4","boxes":["10"],"confirmed":true}`.
   Die Boxenpflege erstellt pro Format einen eigenen Bogen. Vormerkungen ohne
   festgelegtes Format gelten für die aktuelle Auswahl. Erst nach dem Druck bestätigen.

Der Server benötigt die vorhandene Migration `20261214_set_location_plans.sql`.
Nach Aktualisierung von Server und lokalem Adapter eine neue MCP-Sitzung öffnen.


### Sichtprüfung mit selektivem Nachdruck

`preview_shelf_photo` verwendet POST `/api/v1/set-locations/part-boxes/shelf/photo`.
Codex wertet Fotos aus. Die API erhält ausschließlich strukturierte Beobachtungen.
Pro Fach 1 bis 500 Boxen erfassen. Links unten beginnen und im Stapel nach oben
zählen, dann beim nächsten Stapel rechts unten fortfahren. Schubladen behalten
ihre bestehenden Nummern. Beispiel für ein Teilfoto

```json
{"location":"2","level":"4","complete":false,"renumber":false,
 "observations":[{"box":"3","part_num":"2730","label_box":"3","label_part":"2730",
                  "size":"small","condition":"handwritten"}]}
```

- `box` und `part_num` sind die gesicherte Zuordnung. `label_box` und `label_part`
  beschreiben den Aufdruck. Unlesbare Kennungen als `null` übergeben. Inhalte
  lassen sich aus einem Etikett allein nicht bestätigen. Abweichungen zwischen
  belegter Box und Foto unter `check_contents` vor Übernahme klären.
- Je physischer Box genau eine Beobachtung. Für mehrere Nummern dürfen
  `part_num` und `label_part` jeweils eine Liste wie in der Fachvorschau enthalten.
  Die Reihenfolge spielt beim Vergleich keine Rolle. Bei unvollständiger Zuordnung
  `part_num: null` melden. `check_contents[].observed` übernimmt die Eingabeform von `part_num`.
- Nur bei vollständigem Blick auf alle Boxen `complete=true` setzen. Bei Ausschnitten,
  unklarer Zuordnung oder ungeklärter Nachdruckgröße gibt es keinen ausführbaren Plan.
  Dann `issues` und `current` prüfen. Nur `renumber=true` nummeriert ab 1 neu.
- `condition` erlaubt `good`, `handwritten`, `damaged`, `missing`, `incorrect`,
  `illegible` und `unknown`. Bei `unknown` nachfragen. Intakte, passende Aufdrucke
  bleiben ohne neuen Auftrag. `reprints` nennt die Gründe je Box und das Format.
  `size` nach der Boxfront einschätzen. `small` verwendet Avery 3657 (48,5 × 25,4 mm),
  `large` Avery 3474 (70 × 37 mm). Im Zweifel `unknown` verwenden.
- Für blaue Sichtlagerboxen auch bei großer Front `small` wählen. In die
  Etikettenhalter passen nur die kleinen Aufkleber.
- Änderungen einschließlich entfallender Fundorte und Druckvormerkungen zeigen.
  Erst nach Bestätigung mit `apply_shelf_reorganization` übernehmen. Mengen bleiben
  erhalten. Bereits bestehende Vormerkungen für weiter genutzte Adressen bleiben
  bestehen, neue Formatwünsche ersetzen die bisherige Größe für dieselbe Box.
- In der Boxpflege das gewünschte Format wählen, PDF herunterladen und den
  erfolgreichen Druck bestätigen. Danach die andere Größe bearbeiten.
