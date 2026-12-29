# Softwaredesign

## Einordnung

Dieses Dokument beschreibt Implementierungsgrenzen und Änderungsverträge des bestehenden Systems. Für Systemkontext siehe [High-Level-Design](high-level-design.md), für Komponenten und Startverhalten die [Referenzarchitektur](reference-architecture.md). Verbindliche technische Entscheidungen stehen in [Architekturentscheidungen](decisions.md).

## Boxnummernfilter der Fehlteile

`missing_parts_filter_service.parse_box_filter` normalisiert positive Boxnummern,
führende Nullen und gängige Bereichsstriche. Nur leerer Text bedeutet „alle“.
Ungültige Teilangaben, absteigende Bereiche, IDs außerhalb des SQLite-Bereichs
und Auswahlen über 10.000 Nummern liefern HTTP 400 mit Korrekturhinweis.
`box_id` unterstützt jetzt in beiden Sammlungslisten Einzelnummern, Listen und
inklusive Bereiche. Alte Fehlteil-URLs mit `set_filter` bleiben lesbar; bei
explizitem `box_id` hat der neue Parameter Vorrang. Die JSON-Lesewege bleiben
kompatibel und liefern zusätzlich die eindeutige Mengenzeilenkennung.

## Gemeinsame Sammlungsfilter und Fehlteilprojektion

### Originalverpackte Setkopien

`sealed` garantiert in der Leseauswertung vollständigen Besitz unabhängig von
älteren Einzelzählungen. `collection_ownership_service.effective_owned_quantity`
liefert dafür die Sollmenge im SQL-Aggregat; Setpflege und Dashboard verwenden
diese Projektion. Gemeinsame Bestandsfilter behandeln auch originalverpackte
Kopien ohne Inventarzeilen als vollständig. Fehlteil-HTML und die drei bisherigen
JSON-Lesewege schließen sie über `filter_missing_set_query` aus. Die lokale
Fehlteilermittlung für Rebrickable schließt sie ebenfalls aus beiden Mengenmodellen
aus; bestehende Remote-Einträge werden durch diese Änderung nicht automatisch bereinigt.

Detail-JSON und Mengenfelder behalten die gespeicherten Einzelzählungen.
Der Setfortschritt ist bei `sealed` 100 %, die Detailansicht kennzeichnet Mengen
als Einzelzählungen und zeigt keine Fehlmarkierungen für gültige Mengen.
Nach bestätigtem Statuswechsel aktualisiert das JavaScript Hinweis, Spaltenkopf,
Zeilenstatus und Fortschritt. Andere Statuswerte behalten ihre bisherige
Zählmengenlogik. Statuswechsel füllen keine Mengen auf; weder Datenmigration
noch Bestandskorrektur sind erforderlich.

### Gemeinsame Darstellung und Abfragen

`collection_summary_service` trennt Soll/Ist von Modellteilen und Ersatzteilen
in zwei gruppierten Aggregaten über beide Mengenmodelle. `required`/`owned`
bezeichnen Modellteile, `spare_required`/`spare_owned` Ersatzteile. `is_spare`
ist maßgeblich; Minifigurenteile werden ebenso getrennt. Mengen bleiben
gespeichert und werden für die neue Auswertung nicht transformiert.
Gemeinsame Bestandsfilter und Teilesortierung beziehen sich auf Modellteile.
Detail-GET und bestätigte Speicherantworten liefern zusätzlich
`spare_completeness_percentage` (null ohne erfasste Ersatzteile). Das JavaScript
aktualisiert beide Anzeigen nach Bestätigung. Dashboard-Prozentwerte nutzen
neue Modellaggregate, während physische Gesamtbestände und bisherige
Mengen-Snapshots weiterhin Ersatzteile enthalten. Historische Snapshots werden
nicht nachträglich umgeschrieben.

### Bereinigung gezählter Ersatzteile

`spare_reconciliation_service` plant Transfers je `(user_set_id, part_num,
color_id)` über `User_Parts` und `UserMinifigurePart`. Fehlende Modellzeilen
bekommen höchstens ihren Bedarf aus positiven gezählten Ersatzmengen derselben
Gruppe. Reguläre Zeilen werden vor Minifigurenteilzeilen, dann nach ID bedient.
Jede Quelle wird nur einmal verbraucht; doppelte Modellzeilen können keine Menge
vervielfachen. Sollmengen, Identitäten, Status und physische Gesamtmengen bleiben
erhalten. Originalverpackte Kopien sind ausgeschlossen. Dies ist eine explizite
Bereinigungsaktion, kein Nebeneffekt eines GET oder einer normalen Eingabe.

`POST /set_maintain/reconcile_spares` materialisiert alle Treffer der aktuellen
validierten Filterauswahl vor der Änderung, unabhängig von Seitengröße und
Pagination. Ungültige oder mehrfache Filterwerte liefern 400, statt den Umfang
auszuweiten. Ein sitzungsgebundenes Formulartoken schützt die Aktion (403 bei
ungültigem Token). Die Route besitzt Commit/Rollback und kehrt nach Erfolg mit
Ergebniszählung in denselben Listenkontext zurück. Das Formular funktioniert
auch ohne JavaScript. Jede Mengenänderung vergleicht den alten Wert und die
vollständige Zeilenidentität sowie den weiterhin nicht originalverpackten
Setstatus; Konflikte oder Speicherfehler rollen alle Transfers zurück (409).
Dies gilt für diese Bereinigungsaktion; die bestehenden Mengenendpunkte sind
dadurch nicht umgestellt. Wiederholung ohne neue Eingaben verändert nichts.

### Lagerplatz der Setbox und Listenfilter

`User_Set.storage_location` ist eine optionale Ortsangabe der Setbox, keine
Zuordnung von losem Teilebestand zu `StorageUnit`. Die nullable Textspalte bleibt
das Speicherformat. `set_storage_service` stellt die beiden nativen Dropdowns
bereit: `storage_tower` und `storage_position` müssen gemeinsam übermittelt werden.
Gültig sind ganze Zahlen von 1 bis 1000, zwei leere Werte zum Entfernen oder das
Paar `legacy` zum Beibehalten eines vorhandenen freien Texts. Ein gleichzeitiges
`storage_location`-Feld wird abgelehnt. Die JSON-Antwort bestätigt beide
normalisierten Auswahlwerte als Strings; die Oberfläche behandelt sie gemeinsam
als Entwurf und erhält sie bei fehlgeschlagenem Speichern.

Gespeichert wird `Turm NN / Position NN von unten`, Position 1 ist unten.
Die Auswahl umfasst mindestens Turm 1–29 und Position 1–15; höhere gespeicherte
Nummern erweitern sie um jeweils die nächste Nummer (höchstens 1000). Zwei
Setkopien dürfen denselben Platz verwenden. Vorhandene freie Texte bleiben über
eine ausdrückliche Beibehalten-Option erhalten. Ältere Aufrufer dürfen weiterhin
`storage_location` allein senden: maximal 120 Zeichen ohne Steuerzeichen,
normalisierte Randabstände. Alle Felder werden vor der gemeinsamen Mutation
validiert; eine ungültige Ortsauswahl verhindert auch Mengen-/Statusänderungen.
Die [Vorwärtsmigration](../reference/database-schema.md#lagerplatz-der-setbox)
rechnet bekannte Fototürme unter Erhalt der physischen Plätze um.
Liste und Fehlteile zeigen ihn escaped bei der Setbox; die Setlistensuche
berücksichtigt ihn. Boxnummern, Mengen, Teilefundorte und API-v1-Verträge bleiben
unverändert. Bestandsdaten werden nicht anhand einer Nummernreihenfolge verortet.

`collection_filters.html` besitzt die gemeinsame GET-Filterleiste;
`collection_filters.js` markiert Entwürfe und verhindert den Filterwechsel bei
offenen Mengenänderungen. Suche, Boxnummern, Thema, Status, Teilebestand,
Etikett, Organisation und Seitengröße haben dieselben Parameter und Kontrollen.
`collection_filter_service.py` wendet die gemeinsamen SQL-Filter auf Setkopien
an. Setpflege behält Sortierung, Themengruppen und gespeicherten Listenkontext;
`set_navigation_service.py` erhält Bereichs-/Listenauswahlen auch beim Rückweg.

Die Fehlteile bieten zusätzlich native Kategorie-/Farbe-Links direkt über den
Ergebnissen. `page_url(1, group=...)` behält angewandte Filter bei und setzt die
Seite zurück. Ohne JavaScript funktionieren diese Links als normale Navigation;
mit JavaScript übernimmt `missing_parts.js` die aktuelle Filtereingabe und löst
`requestSubmit()` aus. Dadurch bleibt die bestehende Mengenschutzprüfung des
Filterformulars wirksam. Die aktive Gruppierung ist mit `aria-current` markiert.
Das Korrigieren einer ungültigen Menge zurück auf ihren bestätigten Wert hebt
die Sperre ohne unnötigen Schreibrequest auf; andere ungültige oder noch offene
Mengen behalten ihren Schutz.

`missing_inventory_service.py` liest fehlende reguläre und Minifigurenteile,
wendet die Ersatzteilauswahl an und durchsucht zusätzlich Teilenummer, -name und
Farbe. Gruppierung nach Thema, Kategorie, Farbe oder Box erfolgt stabil vor
Pagination; Seitengrößen sind 25/50/100. Zur Sortierung über beide Mengenmodelle
werden passende Fehlpositionen derzeit im Speicher zusammengeführt. Erst die
aktuelle Seite erhält die bestehende Bild-/Lagerortanreicherung. Native
`details`-Gruppen erhalten Mengenfelder beim Öffnen/Schließen. Die frühere
umfangreiche Inline-Filter-/Tabellenlogik dieser Seite entfällt.

`detail_quantities.js` verwendet für beide Mengenmodelle den vorhandenen
`/update_quantity`-Batchvertrag mit explizitem `part_type` und Datenbankzeilen-ID.
Gleiche Teilenummern oder gleiche IDs verschiedener Modelle bleiben unabhängig.
Die bestätigte Menge löst `quantity:saved` aus; die Fehlteilansicht aktualisiert
Zeilenstatus und Fehlmenge, ohne den Fokus zu verlieren. Abgeschlossene Zeilen
bleiben bis zum nächsten Filterlauf sichtbar; die Zusammenfassung beschreibt
diesen Filterlauf. Fehler behalten Eingaben und bieten Wiederholung. Weder
Datenmodell, Warehouse-Bestand noch API-v1-Verträge werden geändert.

## Verantwortlichkeiten und Verträge

| Bereich | Implementierung und Änderungsvertrag |
| --- | --- |
| HTTP-Eingang | `brick_manager/routes/`: Form-/JSON-Eingaben prüfen, Statuscodes und Antworten festlegen; betroffene Templates und API-Verbraucher gemeinsam ändern |
| Wiederverwendbare Logik | `brick_manager/services/`: Fachlogik, externe Clients und Dateiverarbeitung; Fehler- und Seiteneffekte für Aufrufer nachvollziehbar halten |
| Persistenz | `brick_manager/models.py` und versionierte Migrationen: bestehende Daten erhalten, Transaktionen und Wiederholbarkeit beachten |
| Präsentation | `brick_manager/templates/` und `static/`: Jinja, CSS und Vanilla JavaScript; Formularnamen, JSON-Felder und DOM-Verbraucher synchron halten |
| Komposition | `brick_manager/app.py`: Erweiterungen, Blueprints und Hintergrundaufgaben; Import-Seiteneffekte bei Änderungen und Prüfungen berücksichtigen |

Die Trennung beschreibt die bestehenden Verantwortlichkeiten und die Richtung für Erweiterungen. Sie behauptet nicht, dass bestehende Routen ausschließlich Services verwenden: direkte Modellzugriffe und umfangreichere Routenlogik sind vorhanden.

## Gemeinsame Quellenbibliothek und Verbrauchergrenze

Der heutige Anleitungsablauf ruft `get_instruction_files_for_sets` in
`routes/building_instructions.py` auf und liest die konfigurierten Setordner. Die neue neutrale
Dateiprojektion unter `_library/` verändert weder diesen Ablauf noch dessen Rückgabe-/Download-
Vertrag. Creator baut sie ohne Manager-App-Import aus dem Importmanifest und Dateiindex auf.
Inhaltskennungen sind stabil gegenüber einem späteren kontrollierten Ortswechsel; ein solcher
Wechsel ist noch nicht ausgeführt und benötigt zuvor einen getesteten Verbraucheradapter.

Zuordnungen und Baugruppen sind versionierte Dateien, Analysen/Thumbnails rekonstruierbare
Producer-Ergebnisse. Quellrechte, Agenten-/Menschenreview und Geometrie-/Bauprüfung werden
getrennt geführt. Ein zukünftiger Manager-Service soll diesen Vertrag read-only lesen und die
bestehende PDF-Suche als kompatiblen Fallback erhalten. Details, Schema und Vorschläge stehen
in der [Bibliotheksreferenz](../reference/shared-library.md).


## Gemeinsame UI-Komponenten

Alle 20 von Routen verwendeten Seitenvorlagen erben `base.html`. Dieser Rahmen
bindet Navigation, Sprunglink, Hauptbereich und gemeinsame Ressourcen genau
einmal ein. `page_head` und `page_scripts` erlauben Fachressourcen; Bootstrap
wird vor den Seitenscripts geladen. Seitenkopf und Leerzustand stammen aus
`ui_macros.html`. Dashboard und Setdetail nutzen bewusst fachliche Kopfvarianten.
Farben, Abstände, Karten, Formulare, Tabellen und Rückmeldungen werden zentral
über `design-system.css` definiert. Einzelheiten und Erweiterungsregeln stehen
im [UI-Konzept](ui-design-system.md).

Der gemeinsame Seitenrahmen verändert keine Formularnamen, JSON-Verträge oder Datenmodelle.
Tabellenregionen begrenzen horizontales Scrollen; vorhandene Mengenfarben,
Speicherindikatoren, Filterrückkehr und direkte Mengennavigation bleiben
fachliche Verträge. Leere Teilekategorien besitzen keinen Speichern-Knopf;
der Controller bindet ihn deshalb nur, wenn er vorhanden ist. Mehrere
Scanergebnisse haben je Teil eindeutig beschriftete Lagerfelder und Tabellen.

## Deutsche Darstellung und unveränderte Fachwerte

`register_ui_language()` aus `services/ui_text_service.py` registriert nach der
App-Konfiguration gemeinsame Setstatus, Rückmeldungen und Adresspräfixe für
Jinja. `base.html` serialisiert denselben Katalog mit `tojson` und lädt
`ui_text.js` vor den Fachcontrollern. Browserdialoge, dynamische Tabellen,
DataTables und unbekannte externe Fehler verwenden deutsche Darstellungstexte;
HTML-Ausgaben benötigen weiterhin Escaping oder `textContent`.

Die Oberfläche verwendet durchgängig Deutsch. Katalog-, Farb-, Themen- und
Adresswerte bleiben original, ebenso persistierte Statuscodes, Formular- und
JSON-Schlüssel sowie vorhandene API-Meldungen. Flash-Texte sind Darstellung.
Es gibt keine Sprachumschaltung oder Datenmigration. Begriffe und Ausnahmen
stehen in der [Sprachreferenz](../reference/terminology.md).

## Beispiel: Teile und Lagerorte

`brick_manager/routes/part_location.py` lädt Kategorien über `RebrickableService` und lokale Zuordnungen über `load_part_lookup`. Bei einer Kategorieauswahl werden Teileinformationen mit Lookup-Feldern und gecachten Bildern ergänzt und an `part_location.html` übergeben. Fehler beim Laden führen in diesem Ablauf zu einer Fehlerseite mit Status 500.

Der Ablauf verbindet HTTP-Eingaben, externe Daten, lokale Dateien und Darstellung. Änderungen an Lagerfeldern müssen deshalb neben Modellen auch die auf `PartStorage` basierenden Lookup-Funktionen, Formular-/JSON-Verbraucher und Cache-/Label-Verwendung prüfen. Das vollständige Schema bleibt ausschließlich in der [Datenbankreferenz](../reference/database-schema.md).

## Querschnittsregeln

- Produktionsmodule verwenden überwiegend Top-Level-Imports wie `models` und `services`; keine isolierte Teilumstellung auf relative Imports.
- Bestehende SQLite-Dateien benötigen bei Schemaänderungen Migrationen; `create_all()` aktualisiert bestehende Tabellen nicht ausreichend.
- Externe Antworten, Zeitüberschreitungen und Wiederholungen werden am jeweiligen Integrationsvertrag geprüft. Der lokale Skill `.codex/skills/brick-manager-sync-contracts/SKILL.md` enthält den Arbeitsablauf.
- Eingaben, Dateipfade und URLs an der jeweiligen Grenze prüfen. Geheimnisse und interne Fehlerdetails gehören nicht in öffentliche Antworten.
- UI-Änderungen berücksichtigen Tastatur, Touch, Fokus und verständliche Lade-, Leer-, Fehler- und Erfolgszustände. Dies sind Änderungsanforderungen, keine Behauptung vollständiger vorhandener Barrierefreiheit.

Konfigurationsnamen und Pfade werden in der [Konfigurationsreferenz](../reference/configuration.md) gepflegt; dieses Dokument dupliziert deren Inventar nicht.

## Verifikation und Erweiterung

Route- und Modelltests nutzen möglichst die isolierte Flask-App in `brick_manager/tests/conftest.py`. Die Fixture-Datei isoliert zusätzlich Datenbankpfade für Legacy-Tests, die die Produktiv-App importieren. Das macht deren übrige Start-Seiteneffekte nicht automatisch unbedenklich. Netzwerk- und Dateigrenzen in Tests isolieren; beobachtbare Antworten, gespeicherte Zustände und erzeugte Artefakte prüfen.

Konkrete Befehle und Messwerte stehen in der [Testanleitung](../guides/testing.md) und der [Qualitätsreferenz](../reference/quality-tooling.md). Dieses Dokument enthält keine ungeprüften aktuellen Testzahlen.

Bei einer Erweiterung die betroffenen Produzenten und Verbraucher ermitteln, das Verhalten samt Fehlerpfaden implementieren und prüfen sowie passende Referenzen und das [Logbuch](../logbook.md) aktualisieren. Neue dauerhafte Entwurfsentscheidungen zusätzlich mit Grund und Folgen dokumentieren.

## Implementierte Lagerverwaltung

- `services/storage_service.py`: feste Orte, Behälter, Unterteilungen, initiale
  Ist-Aufstellung, Adressauflösung, explizite Bestandszählung und dreistufige
  Passprüfung (`fits`, `unknown`, `no_fit`). Einfache Alt-Schreibwege passieren eine
  gemeinsame Schutzprüfung; strukturierte bzw. mehrdeutige Zuordnungen erfordern
  die Lagerverwaltung.
- `services/storage_move_service.py`: idempotente Entwürfe, reservierte Pläne,
  Versions-/Geometriesnapshots und atomare Bestätigung. SQLite-Schreiblock vor
  Reservierungs-/Versionsprüfung verhindert konkurrierende Doppelbuchungen.
  Konservativ werden ganze beteiligte Einheiten und Zielaufstellungen reserviert.
  Quelle und Ziel addieren/subtrahieren nur physische Mengen; Setbesitz bleibt gleich.
- `services/part_history_service.py`: eindeutige echte Setvorkommen je Teil/Farbe
  über Inventarversionen, Ersatzteile, Figuren und Untersets; explizite unbekannte
  Jahre/Verknüpfungen und generationsgebundene Katalogabdeckung.
- `services/storage_suggestion_service.py`: Kategorieziele, eigene Planliste,
  Bedarfsstatus, Präferenzen und erklärte Archiv-/Aufnahmevorschläge. Historisch
  belastbare Daten bei unbekanntem Bedarf erlauben manuelle Prüfung, keine
  unbedingte Archivfreigabe.
- `routes/warehouse.py`, `templates/warehouse.html`, `static/js/warehouse.js`:
  CSRF-geschützte Browseroperationen, beschriftete DOM-Regalfront mit Listen- und
  Tastaturalternative, getrennte Planungs-/Bestätigungsaktionen und ID-basierte Labels.

Die Übersicht projiziert unstrukturierte `PartStorage`-Zeilen rein lesend in
Beschriftungsgruppen nach unverändertem Regal-/Fach-/Boxtext. Nur eine eindeutige
Regal-/Fachübereinstimmung erlaubt die Anzeige unter einem festen Fach; fehlende
oder mehrdeutige Adressen bleiben separat. Die Projektion erzeugt weder
`StorageUnit`-Identitäten noch Mengen oder Aufstellungen. Einzelne Inhaltszeilen
werden weiterhin ausschließlich über die bestehende bestätigte Zuordnung aufgelöst.
Unaufgelöste Altbelegung sperrt positive Stellflächen-/Passzusagen, auch bei
bekanntem Regal und unbekanntem Fach. Die Oberfläche begrenzt sichtbare Gruppen
und Inhaltszeilen und rendert Katalog-/Nutzerdaten als Text. Katalogbild-URLs
werden additiv mitgegeben; die Oberfläche akzeptiert ausschließlich HTTP(S),
lädt Bilder verzögert ohne Referrer und zeigt bei Ladefehlern ein Ersatzsymbol.
Die schematische Beschriftungsfront platziert aufsteigende Einträge spaltenweise
von unten nach oben; die wählbare Zeilenzahl ist reine Anzeige, kein Stapelnachweis.
Die DOM-/Tastaturreihenfolge bleibt numerisch aufsteigend. Die gemeinsame
`partIcon`-Darstellung wird auch in den Inhaltstabellen bestehender und bestätigter
Behälter verwendet; dadurch gelten Bildvalidierung und Ersatzsymbol dort ebenfalls.

Zählkorrekturen erhalten Begründung und Vorher-/Nachherwerte im Bewegungsjournal.
Unbekannte Altfarben können ausdrücklich identifiziert werden; bereits bekannte
Farbidentitäten werden nicht still überschrieben. Das Auflösen einer ursprünglichen
Zuordnung bestätigt deren Migrationsmapping und bewahrt die Rohbeschriftung.

Auflagenpositionen sind relativ zur jeweiligen Unterlage. Fachpositionen sind
relativ zum Fachboden. Die gemessene Freihöhe gilt konservativ über die volle
Tiefe. Stapelumschichtungen werden in physisch bestätigte Einzelschritte zerlegt;
das System verspricht keinen simultanen Flächentausch über noch belegte Ziele.
Eine leere Hülle bleibt eine belegte Basis, bis sie entfernt oder verlagert wird.

Importe veröffentlichen ihre Abdeckung erst nach geprüftem Gesamtabschluss. Ein
fehlerhafter/überlappender Lauf hinterlässt keine scheinbar gültige alte Abdeckung
für gemischte aktuelle Tabellen. Die eigene Planungsprüfung ist an Katalog und
Planliste gebunden und wird bei Änderungen ungültig.

Der CSV-Import verwendet jetzt `catalog_import_service`: Eine betriebssystemweite
Dateisperre am Datenbankordner schützt Hintergrundjob und synchronen POST auch
zwischen Prozessen. CSVs werden in 20.000er-Blöcken in eine temporäre SQLite-Datei
außerhalb des synchronisierten Ordners eingelesen (SQL-Einfügungen in 2.000er-Blöcken).
Downloads und Parsing verändern keine aktiven Katalogtabellen. Textspalten werden
anhand des Modells als Text gelesen; führende Nullen und wörtliche `NA`-Werte bleiben
erhalten. Zahlen und Wahrheitswerte werden typisiert gelesen; ungültige Werte
brechen die Vorbereitung ab. Leere Felder bleiben NULL. Leere kritische Tabellen
werden abgewiesen. Erst nach allen zwölf Dateien übernimmt eine
`BEGIN IMMEDIATE`-Transaktion sämtliche Katalogtabellen über `ATTACH` und
`INSERT ... SELECT`. Jede Teilfehler-Publikation wird vollständig zurückgerollt.
Von aktuellen Nutzerdaten referenzierte alte Katalogzeilen und deren vorhandene
Eltern werden vor dem Ersetzen erhalten; CSV-Zeilen haben bei vorhandenen Schlüsseln
Vorrang. Nutzerzeilen und eigene Mengen werden nicht aus einer früheren Vollkopie
zurückgeschrieben. WAL im lokalen Volume erlaubt parallele Leser; Schreibzugriffe
können während der Übernahme warten.
Die konfigurierte SQLite-Verbindungswartezeit beträgt 45 Sekunden; das ist eine
begrenzte Wartezeit, keine Garantie sofortiger Schreibverfügbarkeit. Die
Fortschrittsanzeige bleibt pro Prozess, die Importsperre gilt pro Datenbankdatei.
Dateimanifeste dokumentieren die vorbereiteten Dateien; die gültige Abdeckung
entsteht erst nach Abschluss. Verknüpfungsfehler
bleiben sichtbar. Die Abschlussvalidierung läuft vor dem Ändern der Generation,
damit ORM-Autoflush während dieser Leseprüfung keine Schreibsperre hält.

`runtime_mode_service` setzt im Entwicklungsmodus vor Engine-Erzeugung eine
schreibgeschützte SQLite-URI und für jede Verbindung `query_only=ON`. Ein
Request-Guard blockiert POST/PUT/PATCH/DELETE und andere nicht lesende Methoden.
Dashboard-GETs schreiben in diesem Modus keine Tages-Snapshots. Migrationen und
Scheduler bleiben aus; die gemeinsame Vorlage kennzeichnet den echten Bestand
als schreibgeschützte Entwicklung. Compose ergänzt den Schutz durch einen
schreibgeschützten Datenbank-Mount und eigene temporäre Ausgabeverzeichnisse.
Der Lesemodus verwendet ein eigenes Session-Cookie, damit Vorschau und Produktion
auf demselben Host mit verschiedenen Ports ihre Browserzustände nicht überschreiben.

`collection_volume_service` startet keine Flask-App. `seed` kopiert eine gestoppte,
fertig synchronisierte Quelle mit Journal in einen privaten Arbeitsordner, prüft
Quell-Prüfsummen vor/nach der Kopie und führt Recovery ausschließlich dort aus.
Eine konsistente SQLite-Backup-Kopie wird anhand sämtlicher Tabellen verglichen,
vor dem Start separat gesichert und ohne Überschreiben atomar im Ziel verlinkt.
Ein Marker dokumentiert die Initialisierung. `check --require-marker` öffnet nur
lesend und validiert Integrität/Sammlung; vorhandene Fremdschlüsselverletzungen
werden berichtet, nicht durch Löschen behoben. Die Startskripte brechen bei
fehlendem/falschem Volume oder einem fehlgeschlagenen Docker-Befehl ab.

Aktuelle Adressen kommen aus dem Aufstellungsmodell. Die Desktop-Lesefelder
bleiben erhalten und werden additiv um IDs/Mengen/Adressinformationen ergänzt.
Ein alter PUT auf strukturierte oder mehrdeutige Fundorte antwortet nach gültiger
Authentifizierung mit 409. Der Legacy-Lookup liefert alle Orte und nur bei genau
einem Treffer einen primären Ort. Druckdateien unterscheiden gleich beschriftete
Einheiten über ihre ID; Druckstatus erfordert eine gesonderte Bestätigung.

Schema und Upgrade: [Datenbankreferenz](../reference/database-schema.md).
Kriterien und Tests: [Lagerabnahme](../plans/storage-acceptance.md).

### Explizite Etikettenvormerkungen

`services/label_queue_service.py` speichert jede explizite Vormerkung separat als
nicht geheime JSON-Präferenz in `ConfigSettings` unter
`warehouse_label_request:<sha256>`. Der Schlüssel hasht das kanonische Ziel:
physische `unit_id` oder unveränderte Altfundorttexte. Einzelne Schlüssel vermeiden
verlorene Änderungen an einer gemeinsam gespeicherten Gesamtliste. Diese additive
Nutzung der vorhandenen Präferenztabelle benötigt keine Schemamigration und lässt
bestehende Druckstatuswerte unangetastet.

Die CSRF-geschützten `/warehouse/label-marks`-Operationen markieren, entfernen,
rendern und bestätigen. PDF und Bestätigung verwenden Generation und Fingerabdruck
der tatsächlichen Etiketteninformationen; Altgruppen enthalten zusätzlich ihre
Inhaltszeilen-IDs. Die Bestätigung prüft unter SQLite-Schreiblock alle Ziele vor
atomarem Statuswechsel und Entfernen der Vormerkungen. Veraltete Bestätigungen
liefern 409. Wiederholtes Bestätigen erzeugt keine weiteren Änderungen.

`static/js/label_marks.js` bindet den eigenständigen Vormerkungsbereich auf der
bestehenden Box-/Etikettenseite an. Pro Download wählt der Browser 24 große oder
40 kleine gültige Vormerkungen ab Position 1 aus. Feste Größen haben Vorrang vor
freien Größen. Bis zur Bestätigung oder Freigabe der Auswahl bleiben weitere
Downloads gesperrt. Die Bestätigung sendet dieselben Schlüssel, Generationen und
Fingerabdrücke wie der PDF-Aufruf. Die API unterstützt weiterhin Teilauswahlen.
Alte manuelle Druckauswahlen behalten ihren
bisherigen Vertrag. Bilder werden in einer gebündelten Inventarabfrage je Übersicht
aufgelöst, damit fehlende Teile-Stammbilder nicht zu einzelnen Abfragen je Lagerzeile
führen. Exakte Farbe wird bevorzugt; bei unbekannter Farbe bleibt die Ersatzvorschau
als solche fachlich ungeprüft.

Die Lagerübersicht merkt sich das zuletzt ausgewählte einzelne Fach unter
`brick-manager.warehouse.last-shelf` im lokalen Browserspeicher. Beim initialen
Aufbau wird nur dieses oder das erste numerisch sortierte Fach gerendert. Gelöschte
IDs und gesperrter Browserspeicher fallen auf das erste Fach zurück; manuelles
„Alle Fächer“ gilt bis zum nächsten Seitenaufruf. Die Browser-Startabfrage verwendet zusätzlich den fachweisen Datenvertrag:
`/warehouse/data?view=focused&shelf_id=<id>` lädt katalogangereicherte Altinhalte
nur für das gewählte Fach. Ohne gültige ID wird das erste natürlich sortierte
Fach gewählt; `all=1` fordert die Gesamtansicht ausdrücklich an. Globale
Zähler stammen aus einer schlanken skalaren Projektion. Ungeklärte Gruppen
werden zunächst ohne Inhaltslisten übertragen und über
`/warehouse/contents/<id>/group` beim Öffnen geladen. Die globale Inhaltsauswahl
für Bearbeitungsformulare lädt `/warehouse/contents` erst bei Bedarf. Bestätigte
Einheiten und ihre Inhalte bleiben für Navigation und Umbuchung verfügbar.
Der bisherige vollständige `/warehouse/data`-Vertrag bleibt kompatibel.
Schnell folgende Fachwechsel verwenden eine Antwortgeneration; veraltete
Antworten überschreiben die aktuelle Auswahl nicht. Archivaktionen warten auf
den abgeschlossenen Fachwechsel.

Der additive Index `ix_inventory_part_color_image` auf
`rebrickable_inventory_parts(part_num, color_id, img_url)` deckt die gebündelte
Bildsuche ab und vermeidet den Scan der gesamten Inventartabelle. Die neue
Migration `20261115_warehouse_image_lookup.sql` erzeugt ausschließlich diesen
Index; angewendete frühere Migrationsartefakte bleiben unverändert.

## Aufgabenbezogene Lageroberfläche

`routes/warehouse.py` rendert die Lagerseiten mit gemeinsamem Sitzungstoken,
Seitenschlüssel und Navigation. `/warehouse` enthält Übersicht und ausgewählte
Boxdetails. `/warehouse/intake`, `/warehouse/reorganize`, `/warehouse/box-types`,
`/warehouse/locations`, `/warehouse/capture` und `/warehouse/settings-page` rendern
nur ihre jeweiligen Arbeitsformulare. `static/js/warehouse.js` bleibt der gemeinsame
Controller für Optionen, sichere Textdarstellung, Fehler und API-Aufrufe; Bindungen
und zusätzliche Abfragen richten sich nach vorhandenen Seitenelementen.

Die Bestandserfassung ist von neuen Zugängen und bestätigten Bewegungen getrennt.
Ein Legacy-Inhalt wird über `/warehouse/capture?storage_id=<id>` zur Zuordnung
übergeben; stabile Einheitenlinks bleiben `/warehouse?unit_id=<id>`.
Bewegungsformulare zeigen nur die Felder ihrer Vorgangsart. Ausgeblendete Eingaben
sind deaktiviert und werden nicht als versteckte Altwerte übertragen.
Fachbeschriftung verwendet die bestehende Ortshierarchie und eine separate
Druckansicht im Browser; Boxetiketten verwenden weiterhin die bestehende
Etikettenerzeugung und Vormerkung. Es werden keine neuen Persistenzformate benötigt.

Die Regelansicht verwendet für Kategorien eine Namensauswahl. `GET /warehouse/settings`
liefert dafür additiv `categories` mit `id` und `name`; `category_rules` enthält
zusätzlich `category_name`. Auswahl und Übersicht zeigen Katalognamen, während
der bestehende Schreibvertrag weiterhin die numerische `category_id` verwendet.
Leere Kataloge sperren die Kategorieauswahl und das Speichern mit einem erklärenden
Hinweis. Fehlt die Kategorienliste in einer älteren Serverantwort, zeigt die
Oberfläche dagegen einen Lade-/Aktualisierungsfehler statt eines leeren Katalogs
oder einer Aufforderung zum Neuimport. Eine vollständige Antwort nach erneutem
Laden gibt die Auswahl wieder frei. Namen werden im Browser als Text behandelt;
fehlende Namensinformationen gelten nicht als Nachweis gelöschter Kategorien.

## Sammlungsstabilität und skalare Übersichten

### Setliste und eigener Arbeitsbereich

`/set_maintain` stellt die gefilterte und paginierte Sammlung dar. Echte Links
führen auf `/set_maintain/<user_set_id>/details`; die technische Identität bleibt
die physische Kopie, nicht die Katalognummer. Diese HTML-Route ergänzt den
bisherigen JSON-Endpunkt `/set_maintain/<user_set_id>`, dessen Antwortvertrag
erhalten bleibt. `set_maintenance_service.py:inventory_details` liefert das
gemeinsame Lesemodell mit gebündelten Katalogbild-/Lagerabfragen. Nur der
HTML-Arbeitsbereich ergänzt `unassigned_minifig_parts`: zur Kopie gehörende
Teile ohne passende Figur bleiben bearbeitbar, ohne die Figurenzuordnung zu
verändern oder den alten JSON-Vertrag zu erweitern.

Die neue Detailseite verwendet ein einheitliches explizites Speichern. Mengen,
Status und Sammelentwürfe werden gemeinsam an dieselbe kopienbezogene Route
gesendet. Die Felder `part_id_<id>` und `minifig_part_id_<id>` bleiben getrennt.
`apply_set_edits` löst alle Ziele innerhalb der Kopie auf und prüft vor einer
Zuweisung Ganzzahlen, Grenzen und Status. Leere Änderungen, unbekannte oder
mehrfach genannte Felder und fremde Inhalte werden abgewiesen. Die Route besitzt
Commit/Rollback. Die neuen strikten Bereichsfehler ersetzen nicht die weiter
kompatible Begrenzung in den alten Schreibverträgen.

Bei JavaScript-Saves bestätigt JSON die tatsächlich angenommenen Werte und den
Fortschritt. Der Controller aktualisiert den bestätigten Vergleichsstand,
überschreibt keine während der Anfrage neu bearbeiteten Werte und meldet nur
bei vollständig bestätigtem aktuellem Entwurf Erfolg. Nach verlorener Antwort
gelten betroffene Werte als ungewiss und werden bei Retry erneut explizit
gesendet. Ohne JavaScript führt ein erfolgreicher Formularsave mit 303 wieder
auf dieselbe Detailseite; Fehler rendern korrigierbare Eingaben an dieser Stelle.
Die einzelnen Speichervorgänge sind transaktional; konkurrierende unabhängige
Browser besitzen weiterhin keinen Versions-/Konfliktschutz.

`set_navigation_service.py` rekonstruiert den `return_to`-Kontext ausschließlich
für die lokale Setliste aus erlaubten, typisierten Parametern. Suchtext, Box,
Thema, Status, Inventar, Label, Gruppierung, Seitengröße, Seite und serverseitige
Sortierung bleiben erhalten. Sortierausdrücke sind fest vorgegeben; Teilmengen
werden über skalare Summen sortiert. Ungültige Rückziele werden nicht übernommen.
`returned_box` und ein stabiler Zeilenanker erlauben Fokus-/Positionswiederherstellung.
Die Liste erklärt nicht mehr vorhandene Treffer und korrigiert ungültig gewordene
Ergebnisseiten. Beim Browser-Zurück wird ein veralteter Listenstand neu abgefragt.
Browserlokale Scrollwerte und geöffnete Übersicht sind eine Ergänzung; ohne
Sitzungsspeicher bleibt die Rückkehr über Link und Zeilenanker nutzbar.

`set_detail.html`, `set_detail.js` und `set_detail.css` enthalten ausschließlich
den Arbeitsbereich der Kopie. Sammelaktionen und Mengenfilter verwenden die
fachliche Sollmenge des jeweiligen Eingabefelds statt Tabellenspaltennummern.
Das gilt auch für den kompatiblen alten Renderer. Ausgeblendete Mengen bleiben
Teil einer ausdrücklich bestätigten Sammelaktion. HTML-Tabellen scrollen auf
schmalen Bildschirmen innerhalb ihres Bereichs; beschriftete Mengenfelder,
Fehlertexte und eine direkte Tab-Navigation zwischen Mengenfeldern erhalten den
Tastaturzugriff. `adjacentQuantity` im Detailcontroller überspringt deaktivierte,
schreibgeschützte und ausgeblendete Felder sowie alle Nachfahren geschlossener
`details` explizit. Clientrechtecke allein reichen für diese native
Einklappfunktion nicht zuverlässig aus. Tab/Umschalt+Tab verschieben nur den
Fokus; Enter/Umschalt+Enter speichern weiterhin zuerst. An den beiden Enden
wird Tab nicht abgefangen, damit der Arbeitsbereich verlassen werden kann.
Bild-Schaltflächen bleiben in der normalen Tastaturreihenfolge erhalten.

### Farbgruppen und gemeinsames Erscheinungsbild

`navbar.html` lädt nach den Seitenstilen `static/css/design-system.css` als
gemeinsame Token-/Komponentenebene. Navigation, Bootstrap-Aktionsflächen,
Lagerpanels, Setdetail und Dashboard bleiben in ihren bestehenden Templates;
es gibt keine neue Frontend-Laufzeit oder Layout-Frameworkmigration.
`ui_macros.html` bindet dekorative lokale Symbole aus `brand/icons.svg` ein;
Signet und Illustrationen liegen als native SVG vor. PNG/ICO sind Exporte des
SVG-Signets. Die Systempräferenz für reduzierte Bewegung wird berücksichtigt.

Die HTML-Detailroute aktiviert `inventory_details(..., include_visuals=True)`.
Nur dieser Modus ergänzt validiertes `color_hex` (exakt sechs Hexstellen) und
`color_transparent`; der bestehende JSON-Lesevertrag bleibt unverändert.
Unbrauchbares RGB wird als unbekanntes Muster dargestellt und nicht in CSS
übernommen. Fehlt `color_hex` vollständig (etwa wenn Jinja neue Templates lädt,
während der laufende Python-Prozess noch das vorherige Lesemodell liefert),
validiert das Farbmuster-Makro das bestehende `color_rgb` selbst: genau sechs
Hexzeichen, Ausgabe als `#RRGGBB`. Ein ausdrücklich ungültiges `color_hex=None`
wird nicht durch Rohdaten ersetzt. So bleiben bekannte Farben auch über diese
Versionsgrenze sichtbar, ohne Datenbankänderung oder neuen JSON-Vertrag.
Native verschachtelte `details` gruppieren innerhalb regulärer,
Ersatz- und jeder Minifigurensektion alphabetisch nach Farbnamen. Alle Mengen
bleiben im selben Formular, auch bei zugeklappten Gruppen.

`set_detail.js` berechnet Zustände und Gruppenzähler aus den aktuellen
Eingaben, getrennt vom bestätigten Speicherstand. Status `complete` verlangt
eine gültige ganze Menge gleich Soll; andere gültige Mengen sind `missing`,
ungültige `invalid`. Hintergrund und Text kennzeichnen den Zustand gemeinsam.
Suche/Abweichungsfilter verstecken leere Gruppen und öffnen Treffer; Validierung
öffnet alle `details`-Vorfahren des fehlerhaften Feldes. Ein Save ersetzt kein DOM
und öffnet manuell geschlossene Gruppen nicht erneut. Vollständiges Neuladen
setzt die standardmäßig offenen Farbgruppen zurück. Enter überspringt weiterhin
Mengen ohne sichtbare Clientrechtecke und in geschlossenen Gruppen. Es gibt
keinen zusätzlichen Schreibvertrag.

### PDF-Setetiketten

`POST /set_maintain/generate_label` akzeptiert eine positive ganzzahlige `set_id`
(auch als Zeichenkette) und eines der unterstützten Formate als `box_size`.
Ungültige Eingaben liefern 400, fehlende Kopien 404, Erzeugungsfehler 500.
Erlaubte Formate sind `MB-1`, `MB-4` und `BIG-BOX`. Erfolg liefert ausschließlich
`application/pdf` als `<box_id>_<box_size>.pdf`.
Auf ausdrücklichen Nutzerwunsch ersetzt dieser Vertrag die frühere XML-Ausgabe;
deren Vorlagen und Ersetzungscode sind entfernt. Kein Konverter oder zusätzlicher
Exportprozess bleibt bestehen. `set_label_service.py` rendert mit ReportLab:
MB-1 als A4-Kreuz auf einer Seite, MB-4 mit Deckelmotiv und vier Seitenstreifen
auf zwei, Big Box auf drei A4-Querseiten. `BOX_DIMENSIONS_MM` enthält die vom
Nutzer genannten physischen Maße 160/110/50, 320/225/50 und 305/229/102 mm.
Etiketten berücksichtigen mindestens 5 mm Abstand pro Kante und das druckbare
A4-Limit 277 × 190 mm. Lange/kurze Seiten bleiben unterschieden; je nach Höhe
passen vier oder zwei Streifen auf eine Seite. Schnittmaße stehen in der
[Benutzeranleitung](../guides/user-guide.md#setetiketten-herunterladen).

Die Seitenbögen verwenden gemeinsame horizontale Schnittkanten ohne Stege:
Zeilenhöhe entspricht exakt der Etikettenhöhe, alle linken Kanten liegen bei
10 mm einschließlich kürzerer Streifen. Der gesamte Block ist vertikal zentriert.
Dadurch können Reihen und gleich breite Paare mit dem Papierschneider getrennt
werden, ohne zusätzliche Zwischenstreifen auszuschneiden. MB-1 behält sein bereits
anliegendes Kreuz; Etikettenmaße und PDF-Seitenzahlen ändern sich nicht.

Eingebettete Vera-Schriften stammen aus ReportLab, nicht dem Betriebssystem.
Namen werden als Text mit begrenztem Umbruch/Verkleinerung und nötigenfalls
Auslassungszeichen gezeichnet; Bilder behalten ihr Seitenverhältnis.
`PrintScaling=None` und ein Hinweis auf jeder Seite unterstützen 100-%-Druck.
Bildabrufe erlauben nur HTTPS zu `cdn.rebrickable.com`/`rebrickable.com`, ohne
Zugangsdaten, Sonderports oder Weiterleitungen. Connect-/Read-Timeout 3/10 Sekunden,
15-Sekunden-Streamprüfung, höchstens 8 MiB und 25 Millionen dekodierte Pixel;
PNG/JPEG/WebP werden auf maximal 2600 × 2600 Pixel reduziert und auf Weiß gelegt.
Ein URL-Hash adressiert den Cache unter `CACHE_FOLDER/set_labels/`; fehlerhafte
Einträge können neu geladen werden, Schreibfehler im optionalen Cache verhindern
den Druck nicht. Ohne Bild entsteht ein beschrifteter Platzhalter, angekündigt
über `X-Label-Warning` und sichtbare Browserrückmeldung.

Eine temporäre Datei in `OUTPUT_FOLDER` ersetzt das PDF-Ziel atomar;
fehlgeschlagene Ersetzungen erhalten die vorige Datei und entfernen temporäre Reste.

Die Route bereitet den Download vor und bestätigt erst dann den bestehenden
automatischen `label_printed`-Status. Fehler rollen die Datenbanktransaktion zurück;
eine bereits erzeugte Datei kann bei einem anschließenden Commitfehler bestehen
bleiben. Der Status ist kein Nachweis physischen Drucks. Der Browser zeigt
Fortschritt, Fehler und erneuten Versuch an der Zeile, hält den Listenkontext und
aktualisiert nach Erfolg Kontrollkästchen und Statusanzeige ohne Neuladen.

### Mengenidentität und Speicherung

`collection_quantity_service.py` behandelt die Identität einer Mengenzeile als
`(part_type, part_id)`: `regular` und `minifig` haben unabhängige ID-Räume.
Dashboard-Batches werden vollständig validiert und aufgelöst, bevor eine Menge
zugewiesen wird. Fehlende Ziele liefern 404, mehrdeutige untypisierte Altaufrufe
409 und doppelte/ungültige Ziele 400; der gesamte Batch bleibt dabei unverändert.
Die Route besitzt Commit/Rollback. Erfolgsantworten enthalten additiv `updates`
mit Typ, ID und tatsächlich gespeicherter (begrenzter) Menge. Eindeutige alte
Payloads ohne Typ bleiben gültig. Die Setpflege akzeptiert weiterhin ganzzahlige
Ziffernstrings, aber keine Booleans, Dezimalwerte oder unbekannten Typen.

`static/js/detail_quantities.js` ersetzt den alten jQuery-Inline-Autosave in den
Dashboarddetails. Delegierte Eingaben und eine Batch-Warteschlange erhalten die
neueste Eingabe, bestätigen konkrete Serverwerte und behalten Fehler bis zum
sichtbaren Retry. Der kompatible ältere Set-Renderer serialisiert analog pro
logischer Teilidentität; sein Formularabschluss wartet auf laufende Mengenänderungen und darf
nach einem Setwechsel kein anderes Formular absenden. Diese Warteschlangen lösen
keine gleichzeitigen Änderungen durch unabhängige Browser/Sitzungen; eine solche
Versionsprüfung bleibt ein eigenes Schema-/Vertragsthema.

`collection_summary_service.py:set_quantity_totals` berechnet pro paginierter
Setliste nur skalare Summen regulärer, Ersatz- und Minifigurenteilzeilen für die
sichtbaren Set-IDs. Es werden dafür keine Inventarobjekte geladen. Physische
Setkopien bleiben nach `user_set_id` getrennt, leere Sets ergeben null. Suchfilter
und dargestellte Zeilenthemen verwenden getrennte Variablen.

`backup_service.py` verwendet die vorhandene SQLite-Backup-API und den tatsächlichen
Engine-Pfad. Der geplante App-Wrapper beschafft diesen im App-Kontext und isoliert
Fehler weiterhin vom Scheduler. Gleichzeitige Sicherungen haben kollisionsfreie
Namen; Rotation erfolgt erst nach erfolgreicher Sicherung und ausschließlich für
eigene, ältere reguläre Backup-Dateien. Fremde/manuelle Dateien und Symlinks
werden nicht entfernt. In-memory- und Nicht-SQLite-Engines werden übersprungen.
App-Initialisierung und Schedulerkonfiguration wurden dabei nicht umgebaut.

Weitere bestätigte Altlasten und ihre noch nicht umgesetzten Prüfungen stehen im
[Verbesserungsplan](../plans/architecture-usability-improvements.md).

## Boxnummer und Etikett beim Einlagern

`GET /api/v1/storage/next-box?location=4&level=2` liefert beispielsweise
`{"box":"3"}`. Der Server sucht die kleinste freie positive Nummer in dem
beschrifteten Fach. Er berücksichtigt bestehende Legacy-Adressen und aktive
physische Behälter, einschließlich gestapelter Boxen. Der Vorschlag wird
beim Lesen nicht reserviert.

`PUT /api/v1/parts/{part_num}/storage/assignment` übernimmt die bisherigen
Lagerortfelder und optional `require_free` und `label_format`. Mit
`require_free: true` prüft der Server die Nummer unter einer SQLite-Schreibsperre
erneut und meldet eine inzwischen belegte Nummer mit HTTP 409. Eine optionale
Vormerkung (`avery_3657` oder `avery_3474`) wird gemeinsam mit dem Fundort
gespeichert. Wiederholte Speicherung derselben Box im selben Format erzeugt
keine doppelte Vormerkung. Der bisherige PUT bleibt für manuelle Änderungen
ohne Druckvormerkung verfügbar. Strukturierte und mehrdeutige Fundorte werden
weiterhin über die Lagerverwaltung bearbeitet.

## BrickLink-Nummern im Desktop-Katalog

`GET /api/v1/parts/{part_num}` sucht zuerst exakt im lokalen Rebrickable-Katalog.
Bei einem Fehltreffer prüft `services/bricklink_lookup.py` zuerst bestätigte
Offline-Zuordnungen wie [18929c02](https://www.bricklink.com/v2/catalog/catalogitem.page?P=18929c02)
auf `65096`. Für weitere Nummern fragt der Dienst mit konfiguriertem Token
`GET /api/v3/lego/parts/` mit `bricklink_id` und `inc_part_details=1` ab.
Nur ein einzelner Treffer ohne Folgeseite, dessen `external_ids.BrickLink`
die angefragte Nummer enthält, kommt infrage. Das Ziel muss lokal vorhanden sein.

Der Client verwendet die zurückgegebene `part_num` für Sets, Lager und Änderungen.
Diese Folgeendpunkte übersetzen selbst keine Nummern. Fehlende oder mehrdeutige
Zuordnungen liefern weiterhin 404. Bei Timeout, ungültigem JSON oder einem
HTTP-Fehler außer 404 liefert die Katalogsuche 503 mit `Part lookup unavailable`.

## Fachvorschläge für den Desktop-Client

Die Teileauskunft liefert unter `category_shelves` bis zu drei klassische Regal-/Fach-Kombinationen mit anderen Teilen derselben Kategorie. Je Fach zählt jede andere Teilenummer einmal. Einträge mit Menge null Stück oder fehlender Adresse werden ausgelassen. Bei Gleichstand entscheidet die textuelle Sortierung nach Regal und Fach. Eine unbekannte Menge ist zulässig. Die Fachliste ist eine Orientierung bei der Platzwahl.

Beim Erzeugen eines Teileboxetiketts wählen Boxpflege und Lagerverwaltung das
Bild aus den Inventarbildern derselben Teilenummer. Eine bekannte Lagerfarbe
außer Schwarz hat Vorrang. Andernfalls bevorzugt die Bildauswahl für den Druck
Rot, Hellgrün oder Orange. Fehlen Inventarbilder, dient das Stammbild als
Ersatz. Diese Auswahl betrifft die Darstellung. Die Farbe der Bestandszeile
bleibt erhalten. Die gemeinsame Adressformatierung für PDF und Einzelbild
steht in `label_service.py`.

### Teilefamilien im Scanner

Die Teiledetailantwort enthält `storage_family` mit Teilenummer, Name,
Lagerbelegung (`stored`) und Katalogwurzel (`root`). Eine rekursive Abfrage
verfolgt A- und M-Beziehungen in beiden Richtungen. Gemeinsame Vorfahren
verbinden Geschwister. Die Beziehung beschreibt eine Teilefamilie und enthält
keine zeitliche Nachfolgerichtung. Der Client trennt Lagernummer und erkannte
Identität. Die Wahl der separaten Lagerung liegt in seinen lokalen Einstellungen.

Das optionale Feld `register_variant_name` der Scanner-Zuweisung legt beim
ausdrücklichen separaten Speichern eine fehlende Variantenkennung mit der
Kategorie ihrer vorhandenen numerischen Basis an. Variantenanlage, Boxzuweisung
und optionale Druckvormerkung gehören zur selben Transaktion.
