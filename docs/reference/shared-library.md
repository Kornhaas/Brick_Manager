# Gemeinsame Quellen- und Wissensbibliothek

## Ergänzung vom 29. November 2026: Creator und Referenzkatalog

Die zentrale Creator-Wissensbibliothek liegt inzwischen im vom Nutzer gewählten
`\\192.168.178.53\holger\Lego\Wissensbibliothek`. Die nachfolgend beschriebenen Setordner
unter `data/instructions/` bleiben bestehende Quellen und Kompatibilitätsablage; der Creator
legt bei neuen Importen keine zweite Setordner-Sammlung an.

Der Creator kann den vorhandenen Manager-Referenzkatalog zusätzlich **schreibgeschützt**
vergleichen. Sein Adapter verwendet SQLite `mode=ro`, `query_only=ON`, begrenzte Abfragen und
Timeouts. Es werden keine Manager-App, Migrationen oder Hintergrundaufträge gestartet.
Gelesen werden ausschließlich `rebrickable_sets`, `rebrickable_parts`,
`rebrickable_inventories` und `rebrickable_inventory_parts`. Der Manager bleibt Eigentümer
des Katalogs. Besitzmengen, fehlende Teile, Lagerplätze, Konfiguration und Tokens sind kein
Bestandteil dieses Abgleichs und werden nicht geändert.

Die abgeleitete Referenz im Creator nennt Setidentität, Stücklistenversionen und passende
Nummernkandidaten für eingebettete CAD-Komponenten. Sie ist keine automatische Bestätigung
gleicher Geometrie oder kaufbarer Stücklisten: LDraw-/Katalogfarbnummern, alternative
Inventarversionen und die Auflösung von Minifiguren bleiben getrennt. Originalmodelle werden
aus einem Nummern- oder Namensvergleich nicht automatisch ersetzt.

## Ist-Vertrag vom 23. November 2026

Die vom Nutzer gewählte Wurzel bleibt `data/instructions/`. Bestehende PDF-Pfade und beschreibende
Setordnernamen werden nicht verschoben. Der Creator ergänzt `_library/` als anwendungsneutralen
Identitäts- und Beziehungskatalog. Die [Ablageanleitung](../guides/reference-library.md) beschreibt
Bestand und Bedienung; diese Referenz beschreibt Ownership und Verbrauchergrenzen.

| Ebene | Inhalt | Zuständigkeit |
| --- | --- | --- |
| Bestehende Setordner | Original-PDFs und `models/<variante>/...` | Gemeinsame Quellen, additive Importe |
| `_references/` | Originalquellen ohne sichere Setidentität | Keine erfundene Set-/Besitzzuordnung |
| `_library/library.json` | Dauerhafte Bibliothekskennung | Mit Originalen und Reviews sichern |
| `_library/catalog.json` | Inhalts-IDs, Sets, Varianten, Dokumente, Zuordnungen und Baugruppen | Rekonstruierbare gemeinsame Projektion |
| `_library/pairings/` und `modules/` | Versionierte Quellenzuordnung und Baugruppendefinition | Abweichende bestehende Version wird abgewiesen |
| `_library/parts/` | Größen-/Formmetadaten des Teilekatalogs | LDraw-ID-Raum, kein ungeprüftes Mapping auf Bestände |
| `_library/analyses/` | Seitenbilder, Quellenbelege, Vergleiche und Prüfberichte | Reproduzierbare Ableitungen |
| `_creator/` | Vorhandene Importmanifeste, Analyse-Caches und Feedback | Producer-eigene Ablage bleibt referenziert |
| `_projects/` | Entwurfsdefinitionen und generierte Revisionen | Vom ursprünglichen Lernkorpus getrennt |

Dateiinhalte haben `sha256:<digest>` als Kennung; mehrere Pfade können denselben Inhalt vertreten.
Die Wurzel besitzt eine beständige `library:<UUID>`-Kennung. Sets, Modellvarianten, PDF-/Modell-
Zuordnungen und Baugruppen haben eigene Identitäten. Eine Variante enthält Setnummer, Ausgabe und
Variantenlabel; unbekannte Ausgaben bleiben unbekannt. Setidentität ist keine Besitzidentität:
`set:5891` erzeugt insbesondere keinen Datensatz in `user_sets` und keine Teilemengen.

Noch nicht gehashte ältere PDFs behalten einen Pfad-Locator und `pending_fingerprint` statt einer
erfundenen Inhaltskennung. Der Index übernimmt bekannte Import-Fingerabdrücke; er behauptet keine
erneute Vollprüfung aller PDFs. Für den ersten Lernpilot werden die verwendeten Originale vor
Erzeugung erneut gehasht sowie Modellschritte und Fensterposen nachgeprüft.

Der portable JSON-Vertrag liegt unter `_library/schema/catalog-v1.schema.json`; die gepflegte
Vorlage befindet sich im Creator unter `examples/library-catalog.schema.json`. Die ausführliche
gemeinsame Struktur und der Ausbauplan stehen dort in `docs/SHARED-LIBRARY.md`. Bestehende
externe Set-/Teilenummern werden nicht umbenannt. LDraw-Kennungen werden nicht stillschweigend
als Rebrickable-IDs oder vorhandener physischer Bestand interpretiert.

## Aktuelle Verbraucher und Schreibgrenze

Der Creator-CLI ist derzeit der Schreiber des gemeinsamen Katalogs. Eine lokale exklusive
Lockdatei schützt den Indexaufbau; die erzeugte Projektion wird atomar ersetzt. Geänderte
Importmanifeste führen zum Abbruch vor Katalogersetzung. Dies ist keine verteilte Sperre zwischen
mehreren OneDrive-Rechnern. Quell-/Review-Sicherung und Synchronisierung bleiben eigene Aufgaben.

Brick Manager liest weiterhin Setordner mit `get_instruction_files_for_sets` und bedient seine
bestehende PDF-/Bild-Downloadroute. Er konsumiert den JSON-Katalog noch nicht und liefert keine
LDraw-/Studio-Dateien über neue Endpunkte aus. Konfiguration, SQLAlchemy-Schema und App-Start
bleiben unverändert. Dafür wurden keine Produktionsdatenbankoperationen benötigt.

Agenten-Sichtprüfung, Mengen-/Posenprüfung, menschliche Freigabe, Studio-Prüfung und physischer
Probebau sind getrennte Nachweise. Der erste 5891-Pilot umfasst sechs kuratierte gedruckte Schritte
und eine im Generator verwendete Flügelbaugruppe; daraus folgt keine allgemeine automatische
PDF-Rekonstruktion oder Tragfähigkeitsfreigabe.

Die Detailiteration ergänzt eine modellbasierte Baugruppe unter
`_library/modules/architectural-details/v1.json`: Mauerwerksverband, gestapeltes Rillenprofil und
zwei glatte Oberflächenabschlüsse werden anhand ursprünglicher Teileposen erneut geprüft.
Sie besitzt explizite `source_assets` und im gemeinsamen Index `pairing_id=null`; eine passende
PDF-Zuordnung wird dafür nicht erfunden. Der bestehende 5891-Pilot bleibt separat. Die Galerie
liegt unter `_library/analyses/details/v1/`, die generierte Schlossfront unter
`_projects/burgfarrnbach/generated/minifigure-v4-classical/`. Generierte Revisionen zählen nicht
als ursprüngliche Lernquellen. Der Korpus umfasst nun 124 beobachtete Muster aus 154 Hypothesen
über unverändert 1.182 Originalmodelle.

Farbverfügbarkeit, Marktseltenheit, Häufigkeit im Referenzkorpus und eigener Bestand sind getrennte
Fragen. Existenzprüfung von Teile-/Farbkombinationen und optionaler Ersatz seltener Teile sind
vorgemerkt, aber nicht implementiert; der Creator-Bericht weist diese Prüfungen als offen aus.
Die künftige Auswahlregel muss auch ohne UI funktionieren und nach Ersatz erneut Geometrie,
Verbindungen und Erscheinungsbild prüfen. Diese Erweiterung ändert keine Manager-Bestandsdaten.

Die anschließende Fotoiteration ergänzt `_library/modules/lunette-4x2/v1.json` mit erneut
geprüften 20309-/15254-Quellposen aus 10270. Die Generatoranpassung benutzt vier Jumper-Mittelkontakte
und unabhängige Bogenauflager. Sie zählt als dritte modellbasierte/quellenbelegte Baugruppe,
nicht als neue PDF-Paarung oder zusätzliche globale Suchhypothese. Der ursprüngliche Korpus
bleibt bei 124 Mustern aus 154 Hypothesen. Die V5 unter
`_projects/burgfarrnbach/generated/minifigure-v5-sandstone/` enthält drei obere Halbkreisfenster,
größere Quaderflächen mit nativen Nut-Fugen und Detailansichten. Das Nutzerfoto bleibt unter
`_projects/burgfarrnbach/references/` als Projektvorlage mit sichtbarem Urheberhinweis erhalten.
Fensterverglasung, untere Rundbogenfenster und physische Prüfung stehen noch aus.

Der anschließende Architekturschritt trennt Baugeometrie und Gebäudeanordnung. Sieben wiederverwendbare
Rezepte mit Parametergrenzen, lokalen Beispielgeometrien, Platzbedarf, Auflagern und getrennten
Quellen-/Prüfzuständen liegen unter `_library/assemblies/architectural-v1.json`; der gemeinsame
Index verweist darauf über `assembly_stores`. Die Schlossanordnung bleibt projektspezifisch.
Eine separat entworfene 40-Noppen-Fassade und ein Panel mit 11211-Seitennoppen-Bricks und glatten
Tiles benutzen dieselbe Modulschicht; ihre Ausgaben liegen unter `_projects/module-transfer/`.
Die seitliche Tile-Befestigung ist ein begrenzter konstruierter Adapter mit geprüften nativen
Kontaktpunkten, kein neu nachgewiesener Quellmodell-Verbund oder allgemeiner SNOT-Löser.
Die Einbauparameter werden vom Creator geprüft; JSON wird nicht als Programm ausgeführt.
Automatische Kirchen-/Gebäudeerkennung aus Fotos ist weiterhin nicht implementiert. Manager,
Bestandsdatenbank und bestehende Anleitungsrouten erhalten dadurch keine neue Laufzeitkomponente.

## Dünne Wände und Modular-Analyse — Stand 23. November 2026

Der damalige Rezeptkatalog ist `_library/assemblies/architectural-v2.json`; V1 bleibt unverändert
erhalten. Der Creator verwendet standardmäßig eine Noppe starke Tragwände mit ausdrücklich
benannten lokalen Auflager-/Einbauausnahmen. Das Seitennoppen-Panel benötigt keine zweite
Tragwand. Native Tile-Endkontakte werden geprüft; ein beobachteter 10251-Fall mit zwei äußeren
Kontakten ersetzt keine physische Freigabe des konstruierten Gesamtpanels.

`research_stores` verweist auf `_library/analyses/modular-buildings/v1/report.json` und dessen
verlinkte Galerie `index.html`: 14 Originalmodelle, 44.170 aufgelöste Quellplatzierungen,
68 beobachtete Seiten-Tile-Kontakte (26 lückenhaft), 39 PDF-Dokumente und 5.646 Seiten Triage.
19 Cover und zwölf Bauseiten wurden durch den Agenten gesichtet. Triage ist keine vollständige
visuelle Auswertung; Textauswertung ist durch CFF-Schriften eingeschränkt. Setnummern begründen
keine exakte Modell-/Buchvarianten- oder Schrittzuordnung. Diese Forschung ist von ausführbaren
Rezepten und freigegebenen Quellenzertifikaten getrennt; kein KI-Training oder automatische
Regelfreigabe fand statt.

V2-Transferbeispiele und die Schloss-V6 liegen getrennt unter `_projects/`; die beiden
Nutzerbilder des MOC-254909 unter `_projects/roof-references/MOC-254909/` dienen als Dachidee.
Ein neues Walmdach ist noch nicht umgesetzt. 30 neue Dateien wurden additiv hashgeprüft
abgelegt; alle 1.321 vorherigen Manifesteinträge sind erhalten. Die Projektion hat jetzt
1.346 Inhaltsidentitäten; Set-/Varianten-/PDF-/Paarungs-/Quellenmodulzahlen bleiben unverändert.
Manager-Routen, Anwendungsschema und Laufzeit bleiben unverändert.

## 24054-Portal und aktueller Katalog V3 — 23. November 2026

Aktueller Rezeptkatalog ist `_library/assemblies/architectural-v3.json` mit acht Rezepten;
V1/V2 bleiben unverändert. Das neue generische 24054-Holzportal verwendet explizite Clip-Eltern,
Halbnoppenauflager und echte gestufte Bogenkontakte bei einer Noppe Wandstärke. Es ist ein
konstruierter nativer Adapter mit rechnerischen Anschluss-/Auflagerprüfungen und ausstehender
Studio-/physischer Freigabe. Öffnungsposen sind gesonderte Ansichten ohne bestätigte Bewegungsfreiheit.
Die Zahl der ursprünglichen Quellenzertifikate bleibt drei; kein generiertes Beispiel wird Lernquelle.

Ausgaben liegen unter `_projects/module-transfer/generated/timber-portal-v1/` und
`_projects/burgfarrnbach/generated/minifigure-v7-timber24054/`. MPD-Dateien enthalten die beiden
gepinnten 24054-Definitionen samt Urheber-/Lizenzangaben; die Studio-Installation bleibt unverändert.
Die Stückliste zählt native Teile, nicht deren eingebettete Darstellungsprimitive. 24 Dateien wurden
additiv hashgeprüft abgelegt; alle 1.363 vorherigen Manifesteinträge bleiben erhalten. Nun
1.387 Einträge / 1.378 Inhaltsidentitäten, unveränderte ursprüngliche Set-/Varianten-/PDF-/Paarungszahlen.

Der vorgeschlagene Fotoablauf trennt Originalbilder, editierbare Gebäudeabsicht, Wahrnehmung,
Rezeptwahl, Geometrieprüfung und Review. Automatischer Foto-Upload, lokale Bild-KI, Modelltraining
und neue Docker-/API-Dienste sind damit noch nicht implementiert. Manager-Laufzeit, Datenbank
und bisheriger PDF-Vertrag bleiben unverändert.

## Nächste Integration — Vorschlag

1. Gemeinsamen read-only Katalogleser mit Versionsprüfung und Pfadbegrenzung auslagern.
2. Einen Manager-Service hinter den bestehenden Anleitungsablauf setzen; bestehende Treffer und
   Fallbacks zunächst durch isolierte Vertragstests erhalten.
3. Varianten-, Modell- und Nachweisansichten ergänzen. Neue Downloadtypen benötigen eigene
   Routen-/Zugriffsprüfungen; Referenzsets werden nicht automatisch zu Sammlungsexemplaren.
4. Ältere PDFs wiederaufnehmbar fingerprinten, Buchabschnitte/Varianten kuratieren und präzise
   Baugruppenrevisionen mit unveränderlichen Review-Ereignissen versehen.
5. Erst bei konkurrierenden Schreibern einen gemeinsamen Writer/API und Jobablauf einführen.
   Erst nach Verbraucherumstellung eine physische Umbenennung/Verschiebung mit Aliasen und
   Wiederherstellungsprüfung planen. Neue Docker-/DB-Dienste sind dafür heute nicht eingerichtet.

## Fotobox ab 22. Dezember 2026

Der Desktop-Client überträgt ausdrücklich bestätigte Aufnahmen an einen
separaten Dienst auf PlexServer. Der Dienst schreibt ausschließlich in
`D:\BrickKnowledge\library\recognition\samples`. Er greift weder auf den
Creator-Katalog noch auf die Sammlungsdatenbank zu. Die Route
`POST /api/v1/recognition/samples` gehört zum Fotodienst auf dem lokalen
Serverport 8097. Für den SSH-Tunnel und den eigenen Upload-Schlüssel gilt die
[Betriebsanleitung des Clients](https://github.com/Kornhaas/brick_manager_client/blob/3d1f3dd/docs/learning.md).
Gespeichert werden der Bildausschnitt, die vollständige Aufnahme, die bestätigte
Teilenummer und die Erkennungsvorschläge. Die spätere Trennung von Test- und
Trainingsbildern steht noch aus.
