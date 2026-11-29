# Projektsprache und Bezeichnungen

Für selbst geschriebene Oberflächentexte, Dokumentation, Kommentare, Beispiele und generierte Inhalte verwenden wir **Bricks** als allgemeinen Produktbegriff. Der Projektname bleibt **Brick Manager**. Herstellerbezeichnungen werden nicht als allgemeiner Name für Bricks verwendet.

Beispiele: „Bricks verwalten“, „Bricks-Sammlung“ und „Bricks erkennen“. In technischen Python-Bezeichnern die übliche Kleinschreibung verwenden, beispielsweise `identify_brick_part`.

## Sprache der Oberfläche

Die aktive Bedienoberfläche ist deutsch: Navigation, Überschriften, Formulare,
Schaltflächen, Dialoge, zugängliche Beschriftungen, Lade-/Leer-/Fehlerzustände
und dynamische Tabellen. Das HTML-Dokument und das Web-App-Manifest deklarieren
`de`; Tabellenbedienung und formatierte Browserzahlen verwenden deutsche Texte
beziehungsweise `de-DE`. Vorhandene englische Katalog-, Themen-, Teile- und
Farbnamen bleiben Quelldaten und werden nicht pauschal übersetzt.

Die Begriffe **Startseite**, **Übersicht**, **Setpflege**, **Fehlteile** und
**Lagerverwaltung** bezeichnen die Hauptaufgaben. `sealed` wird als
**Originalverpackt** angezeigt; die übrigen Setstatus verwenden durchgängig
dieselben Beschriftungen. **Boxnummer** ersetzt die sichtbare Bezeichnung
„interne ID“. Neue Texte verwenden direkte, verständliche deutsche Formulierungen.

Persistierte Statuscodes, Formularnamen, URLs und JSON-Schlüssel behalten ihre
technische Schreibweise. `ui_text_service.py` und `ui_text.js` lokalisieren
bekannte Status-/Rückmeldetexte an der Darstellungsgrenze. Die ursprünglichen
JSON-Antworten bleiben kompatibel; unbekannte externe Fehlermeldungen erhalten
im Browser einen deutschen, zur Aufgabe passenden Ersatztext.

## Technische Verträge und Quelldaten

Extern festgelegte API-Pfade und Drittanbieterkennungen behalten ihre exakte Schreibweise. Bestehende technische Kompatibilitätsverweise, beispielsweise auf frühere Dateinamen, bleiben gültig. Sie sind keine Produkttexte. Vor einer Umbenennung Aufrufer, Schnittstellen und mögliche Migrationen prüfen.

Originale Katalogtitel, Nutzereingaben und Bestandsdaten werden nicht pauschal umgeschrieben. Die Sprachregel gilt für die von uns verfassten Texte. Sie löst keine Datenmigration aus und trifft keine rechtliche Bewertung.

Die Regel gilt für alle Agenten über `AGENTS.md`. Bei Textänderungen die eigenen Texte prüfen und technisch notwendige Ausnahmen bewusst erhalten.
