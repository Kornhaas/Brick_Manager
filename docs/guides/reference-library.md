# Zentrale Ablage für Anleitungen und Referenzmodelle

## MyBricks4U-Download (experimentell)

`poetry run python scripts/download_mybricks4u.py ZIELORDNER` sammelt über die Sitemap verlinkte
LXF-, IO-, LDR- und MPD-Dateien in einem separaten Ordner. `--catalog-only` erstellt
nur ein Manifest; `--delay` erhöht den Abstand zwischen Abrufen (mindestens drei
Sekunden). Das Manifest enthält Quellen, Prüfsummen und Fehler. Die robots.txt wird
beachtet. HTTPS, Host, Port und fehlende Zugangsdaten werden vor jedem Abruf und
vor jeder Weiterleitung geprüft. Downloads werden erst nach vollständig geschlossenem
Schreiben atomar ohne Überschreiben abgelegt. Acht isolierte Regressionen prüfen
Weiterleitungen, Größenlimit, Timeout, Dateibereinigung und Wiederholung ohne
Netzwerkzugriff. Ein vollständiger Live-Download aller Quellen ist dadurch nicht
verifiziert; das Hilfsprogramm bleibt experimentell.
Die Dateien werden nicht automatisch in die gemeinsame Bibliothek importiert.

## Aktueller Stand

`data/instructions/` ist die vom Nutzer gewählte zentrale Quellenablage für Brick Manager und
Brick Creation Creator. Die Erweiterung betrifft Dateien und Metadaten, keine Datenbanktabellen.
Vorhandene PDF-Pfade bleiben erhalten. Zusätzliche Modelle liegen innerhalb des jeweiligen Sets:

```text
data/instructions/
  31012-Großes Einfamilienhaus/
    6049041.pdf ...
    models/main/Family House (31012).io
    analysis/{instruction,model}/...json
  5891-Apple Tree House/
    4584851.pdf / 4584854.pdf / 4584858.pdf
    models/{main,holiday-house,small-house}/...mpd
    analysis/{instruction,model}/...json
  4956-House/
    4532547.pdf / 4532548.pdf / 4532549.pdf
    models/{main,house-with-arch,small-houses}/...mpd
    analysis/{instruction,model}/...json
  _references/modular-buildings/       vier frühere freie Referenzmodelle
  _references/analysis/reference_model/
  _creator/
    library.json                     Quellenpfade, Set/Variante, SHA-256, Größe
    construction-patterns.json        geprüfte Muster für den Creator
    analysis-index.json              Verweise auf 21 Quellenanalysen
    instruction-index.json           aktualisierter PDF-Gesamtindex
    reviews/                         Rückmeldungsbilder
```

Der Import vom 22. November 2026 erfasste 22 Quelldateien: zehn PDFs, sieben zugesandte digitale
Modelle, vier frühere Referenzmodelle und ein Rückmeldungsbild. 18 Dateien wurden ergänzt; vier
PDFs zu 31012 waren bereits zentral vorhanden. Alle Kopien wurden per SHA-256 geprüft. Ein zweiter
Lauf erkannte dieselben 22 Ziele und kopierte nichts. Originaldateien in Downloads und vorhandene
Testfixtures blieben erhalten. Die zentrale Ablage ist die maßgebliche Arbeitsquelle.

## Erweiterter Bestand vom 23. November 2026

Der neue OMR-Snapshot umfasste 1.183 Downloads: 691 Modelle wurden ergänzt, 489 waren bereits
vorhanden. Ein Wiederholungslauf kopierte nichts und erkannte 1.180 vorhandene Dateien. Zwei
Modelle (364, 40379) haben ungelöste Referenzen; bei 6360 ist die oberste Baugruppe nicht lesbar.
Diese drei Eingaben wurden nicht als vollständige Modelle übernommen. Ein früherer Teilsnapshot
hatte bereits 480 Modelle ergänzt. Später hinzukommende Downloads benötigen einen weiteren Lauf.

65 neue PDFs aus Downloads wurden anhand eindeutiger Setpräfixe bzw. bekannter Buchidentitäten
einsortiert, sechs vorhandene Inhalte erkannt. Die Setordner behalten ihre bisherigen Namen.
Abweichende Inhalte bleiben als Revision erhalten; Originaldateien werden nicht gelöscht.
Bei sechs PDFs war keine Setnummer zuzuordnen: drei sind Etikettenexporte, drei Trophy-Anleitungen.
Letztere wurden als zwei unterschiedliche Inhalte unter
`_references/building-designer-program/instructions/` archiviert, ohne eine Setidentität zu erfinden.

Der aktuelle Index erfasst **11.766 PDFs in 7.101 Ordnern**. Der Creator hat **1.182 Modelle mit
1.359.717 Teileplatzierungen** auf vorgegebene relative Teileposen untersucht und **118 Muster**
beobachtet: 44 Mauerverbände, 62 Ecken, fünf Brick-/Plattenkappen, vier Fensterkombinationen,
eine Türkombination sowie je ein 45°-/33°-Dachmuster. Das sind begrenzte geometrisch geprüfte
Mustervorlagen mit Quellenbelegen, keine Freigabe ihrer Tragfähigkeit.

`_creator/knowledge/catalog.html` enthält die lokale Suche und Links auf LDraw-Vorlagen;
`catalog.json` enthält Quellenhashes, Instanzen, Setzuordnung und Prüfumfang. Unveränderte Quellen
werden anhand von Quell-/Regelhashes wiederverwendet; der Wiederholungslauf nutzte alle 1.182
Caches. Rückmeldungen zum Beibehalten, Verfeinern oder Verwerfen bleiben separat in
`feedback.jsonl` erhalten. Es wurden keine Modellgewichte trainiert und keine neuen Kandidaten
automatisch in den aktiven Generator-Katalog übernommen. Die bisherige Elf-Quellen-Auswahl bleibt
unverändert; der neue Katalog ersetzt nicht den historischen Index mit 21 Einzelanalysen.

Modell-/PDF-Paarungen erfolgen auf Setebene: 403 Gruppen besitzen beides, 567 Set-/Referenzgruppen
nur Modelle und 6.697 nur PDFs. Eine automatische Buch-zu-Modellvarianten-Zuordnung oder visuelle
Auswertung sämtlicher PDF-Seiten ist damit nicht belegt.

Schlossmodell, Stückliste, Prüfbericht, Vorschau und Maßstabsdefinitionen liegen unter
`_projects/burgfarrnbach/`; die Maßstabssammlung zusätzlich unter `_creator/scale-catalog.json`.
Generierte Modelle sind als `generated_model` gekennzeichnet und werden nicht als Lernquellen
erneut eingelesen. Vier frühere temporäre Bildanhänge fehlten an ihren Temp-Pfaden und konnten
nicht nachträglich archiviert werden; Annotationen und neue Vorschau sind erhalten.

## Anzeigegrenzen von Brick Manager

`get_instruction_files_for_sets` in `routes/building_instructions.py` findet PDF-/Bilddateien
direkt im Setordner und ordnet sie anhand des Nummernpräfixes zu. Die Downloadroute erlaubt
weiterhin nur PDF-/Bildformate. Modelle und Analysen in Unterordnern werden deshalb weder
zusätzlich als Anleitung gelistet noch als neues Downloadformat freigegeben. Die Modellablage
ist eingerichtet; eine Modellansicht im Brick Manager wurde nicht implementiert.

Es wurden keine Sammlungssets oder Bestände angelegt, keine SQLAlchemy-Modelle geändert und
keine Migration, App-Initialisierung oder produktive Datenbankoperation ausgeführt. Das
[Datenbankschema](../reference/database-schema.md) bleibt daher unverändert.

## Verwendung durch den Creator

Im benachbarten Creator-Checkout erkennt der Generator die zentrale Ablage und verwendet
`_creator/construction-patterns.json`. Auf anderen Rechnern/bei einem Container-Mount muss
`BRICK_CREATION_LIBRARY` im Creator auf das Wurzelverzeichnis der Ablage zeigen. Diese Variable
ist keine neue Brick-Manager-Konfiguration. Für reine Generierung kann die Ablage read-only
eingebunden werden; Import und erneute Musteranalyse benötigen gezielte Schreibrechte.

Der Katalog verweist auf elf Modelle mit zusammen 13.927 aufgelösten Teileplatzierungen. Die
rechnerischen Musterprüfungen belegen begrenzte Geometrie und Verbindungen, keinen realen
Probebau und keine automatische Zuordnung jedes PDF-Buchs zu einer Modellvariante.

## Sichere Erweiterung und Sicherung

Der nächste umgesetzte Schritt ist der [gemeinsame Bibliotheksvertrag](../reference/shared-library.md):
`_library/catalog.json` verknüpft bekannte Datei-Inhaltskennungen, Sets, Modellvarianten, kuratierte
PDF-/Modellzuordnungen und versionierte Baugruppen. Bestehende PDFs bleiben direkt im Setordner;
noch nicht gehashte Altdokumente werden als `pending_fingerprint` erfasst. Eine Quellenzuordnung
wird nicht aus dem bloßen Setnummern-Match zu einer bestätigten Buch-/Variantenbeziehung gemacht.

Der erste Pilot liegt unter `_library/analyses/pilots/5891-main-v1/`: sechs gedruckte Schritte aus
5891/4584851 sind mit den Modellschritten verbunden und rechnerisch nachgeprüft. Das Fenster mit
zwei 60608-Flügeln ist als versionierte Baugruppe gespeichert und in einer Schloss-V3-Variante
eingesetzt. Sichtzuordnung durch den Agenten, Mengen-/Posenprüfung und noch ausstehende physische
Prüfung werden getrennt ausgewiesen. Die damalige Musteranalyse erreichte 120 beobachtete
Vorlagen aus 150 Hypothesen.

`_library/analyses/window-selection/v1/comparison.html` zeigt Einzelrahmen und komplette
Fensterkombinationen aus dem installierten LDraw-Katalog. 296 Fenster-/Tür-/Scheibeneinträge
wurden erfasst, darunter 56 Fensterkörper; 43 Kandidaten passen nominal in 4×5, 38 in 4×3.
Maße, Formähnlichkeit, geprüfter Einbauadapter und Bestands-/Farbverfügbarkeit sind getrennte
Kriterien. Dieser Index führt keine Teilebestände zusammen und ersetzt keine Rebrickable-IDs.

Die Creator-Befehle `learning-pilot`, `compare-windows` und `index-library` bauen diese Artefakte
auf. Ein zukünftiger Manager-Leser ist in der Referenz als Vorschlag beschrieben; die aktuelle
Anzeige-/Downloadroute bleibt bei PDFs/Bildern.

Die anschließende Detailiteration ergänzt `analyze-details`: Vier weitere beobachtete
Mauerwerks-/Profil-/Oberflächenmuster ergeben insgesamt 124 Trefferarten aus 154 Hypothesen.
Die Quellenbelege und nativen Prototypen liegen unter `_library/analyses/details/v1/`, das
modellbasierte Zertifikat unter `_library/modules/architectural-details/v1.json`. Eine neue
PDF-Paarung wird dabei nicht behauptet. Die Schloss-V4-Dateien einschließlich Gesamtvorschau,
Fensterdetail, Inventar und Prüfbericht liegen unter
`_projects/burgfarrnbach/generated/minifigure-v4-classical/`. Die [Referenz](../reference/shared-library.md)
grenzt die Einbaunachweise sowie noch offene Farb-/Seltenheitsprüfungen ab.

Der Creator-Befehl `import-library` prüft eine gesamte Importplanung vor dem Kopieren.
Identische Zielinhalte werden übersprungen; abweichende Dateien am selben Ziel werden nicht
überschrieben. Neue Dateien werden exklusiv angelegt und anschließend gehasht. Der Ablauf ist
wiederaufnehmbar und verändert keine Datenbank. `compile-library` baut die begrenzten Muster aus
den im Manifest benannten Modellquellen neu auf. Für neue Download-Snapshots und Kandidatenanalyse
sind im Creator `import-omr`, `import-instructions` und `analyze-library` vorgesehen. Eine erneute
Kandidatenanalyse soll nicht beiläufig den aktiven Generator-Katalog ersetzen.

Anleitungen und Modelle zusammen mit ihren Manifesten sichern. OneDrive-Synchronisierung und
ein Wiederherstellungstest wurden nicht geprüft. Originalkopien erst nach unabhängig bestätigter
Sicherung bereinigen. Eine Erweiterung von Anzeige-/Downloadrouten oder automatischen Downloads
ist ein eigener Arbeitsauftrag mit passenden Vertrags- und Sicherheitstests.

Der aktuelle generische Baugruppenkatalog liegt unter `_library/assemblies/architectural-v3.json`;
die früheren V1/V2 bleiben als unveränderte Revisionen erhalten.
Er trennt Baugeometrie, Einbauregeln und Quellenbelege von den jeweiligen Gebäudeanordnungen.
Die unabhängig entworfenen Transferbeispiele und das Seitennoppen-/Tile-Panel liegen unter
`_projects/module-transfer/`. Sie sind generierte Projektdateien und keine zusätzlichen Lernquellen.
Der Creator stellt dafür `publish-assemblies`, `modular-facade` und `cladding-panel` bereit;
die [Bibliotheksreferenz](../reference/shared-library.md) beschreibt Zuständigkeit und Grenzen.

Die gezielte Modular-Auswertung ist unter `_library/analyses/modular-buildings/v1/index.html`
verlinkt: Originalmodellkontakte, PDF-Seitentriage, 19 gesichtete Cover und zwölf gesichtete
Bauseiten bleiben unterscheidbar. Fehlende Quellen sind ausdrücklich markiert. Der Creator-Befehl
`analyze-modulars ROOT --render-samples` erneuert die Berichte; `--skip-pdfs` beschränkt den Lauf
auf Modelle. Generierte einreihige Wände liegen unter
`_projects/module-transfer/generated/side-cladding-v2/` und `manual-facade-v2/`, die Schlossfront
unter `_projects/burgfarrnbach/generated/minifigure-v6-thin/`. Die referenzierte Dachidee ist
noch keine implementierte neue Dachfamilie. Der Manager startet dafür keinen Analyzer und liest
weiterhin seine vorhandenen PDF-Pfade.

Die Referenzstudie für gebogene Holz-Doppeltüren liegt unter
`_library/analyses/door-selection/v1/report.json`, mit nativem Formenvergleich `comparison.png`
und einem ursprünglichen 6034-Wandausschnitt. Sie vergleicht 2554, 24054 und 6105; ein neuer
Generatoradapter ist daraus noch nicht freigegeben. Die vier Nutzerbilder bleiben unter
`_projects/door-references/wooden-double-door/` als Projektvorlagen erhalten. Teilefarbe,
Scharnier-/Bogenpassung und Bewegungsweg sind gesondert zu prüfen.

Der anschließende Creator-Schritt implementiert einen festen 24054-Portaladapter als achtes
Rezept: `timber-portal ROOT --ldraw LDRAW` exportiert den eigenständigen Prototyp,
`landmark --portal timber24054 --scale minifigure ...` baut ihn in die Schloss-V7 ein.
Die Wände bleiben einreihig. Verwende die erzeugten MPD-Dateien zur Übertragung; sie enthalten
die lokal zuvor fehlenden nativen Türdefinitionen. Die rohe LDR-Datei benötigt diese ergänzende
Teilebibliothek. Öffnungsansichten sind Posenstudien und keine bestätigte Bewegungsprüfung.
Die [Bibliotheksreferenz](../reference/shared-library.md) nennt aktuelle Pfade und Prüfgrenzen.
