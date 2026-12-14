# Setboxen per API und Codex umräumen

Eine Boxnummer bezeichnet genau eine physische Setkopie. Suche bei einem Foto mit unleserlicher Boxnummer zuerst nach der Setnummer. Gibt es mehrere Kopien, kläre die Boxnummer vor der Vorschau. Position 1 liegt ganz unten.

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

Verwende die Lager-ID für einen Behälter oder ein einzelnes Fach. Für ältere Bestandszeilen ohne Lager-ID nutze `legacy` anstelle von `<unit_id>` und übergib `location`, `level` und `box` als exakte URL-Parameter. Der MCP-Adapter nimmt die drei Angaben direkt entgegen. Die Abfrage enthält den unmittelbar zugeordneten Bestand. Untergeordnete Fächer sind über `child_units` einzeln abfragbar.

```json
{"observations":[{"part_num":"3001","color_id":0,"quantity":5}]}
```

Jede Kombination aus Teilenummer und Farbe erhält eine gezählte Stückzahl. Eine unbekannte Farbe wird als `null` angegeben. Bei vollständig bekannten Mengen zeigt `difference` die gezählte Menge abzüglich des gespeicherten Bestands. Enthält eine Kombination Bestandszeilen ohne Mengenangabe, bleibt ihre Gesamtmenge offen. Weitere gespeicherte Kombinationen stehen unter `unobserved`. Beide Abgleiche lesen ausschließlich. Der bestehende Entwicklungsmodus mit HTTP-Schreibschutz sperrt auch lesende POST-Anfragen.
