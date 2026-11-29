# Barrierefreiheit

Brick Manager soll bei der Pflege einer Bricks-Sammlung mit Tastatur, Maus und
Touch bedienbar sein. Das [UI-Konzept](architecture/ui-design-system.md) beschreibt
die verbindlichen Gestaltungsregeln für neue und geänderte Arbeitsseiten.

## Umgesetzte Grundlagen

- Gemeinsame Navigation und ein Sprunglink zum Hauptinhalt.
- Beschriftete Formulare, sichtbarer Tastaturfokus und Rückmeldungen zu
  Speicher-, Lade- und Fehlerzuständen.
- Mengenstatus mit Text zusätzlich zur Farbe; Farbgruppen lassen sich einzeln
  öffnen und schließen.
- Direkte Tab-/Umschalt+Tab-Navigation zwischen bearbeitbaren Mengenfeldern auf
  der Setdetailseite. Bildvorschauen bleiben gesondert erreichbar.
- Responsive Karten und Tabellen, die innerhalb ihres Bereichs scrollen.
- Berücksichtigung der Systemeinstellung für reduzierte Bewegung.

## Geprüfte Umgebung und Grenzen

Automatisierte Browserprüfungen verwenden Chromium/Edge mit synthetischen Daten,
unter anderem bei 390 und 1440 Pixeln. Umfang und Nachweise stehen in der
[Testanleitung](guides/testing.md). Das ist keine Behauptung vollständiger
WCAG-Konformität. Eine umfassende Prüfung mit Screenreadern, physischen iPads,
weiteren Browser-Engines und assistiven Geräten steht noch aus. Breite
Inventartabellen erfordern auf schmalen Bildschirmen horizontales Scrollen;
externe Katalognamen und Bilder können fremdsprachig sein. Native Browserdialoge
und deren Sprache hängen vom verwendeten Browser ab.

## Eine Barriere melden

Nutze die [Vorlage für Barrierefreiheit](https://github.com/Kornhaas/Brick_Manager/issues/new?template=accessibility.yml).
Hilfreich sind die Seite, Aufgabe und Schritte, Browser/Betriebssystem,
Hilfsmittel, Zoomstufe und das erwartete Verhalten. Screenshots oder kurze
Aufzeichnungen sind optional. Keine persönlichen Sammlungsdaten oder
Zugangsdaten veröffentlichen. Alternativ kannst du den Projektverantwortlichen
über die im [Verhaltenskodex](CODE_OF_CONDUCT.md) genannte Adresse kontaktieren.
