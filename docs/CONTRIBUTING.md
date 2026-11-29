# Zu Brick Manager beitragen

Danke für dein Interesse. Fehlerberichte, verständlichere Bedienabläufe,
Dokumentation und überschaubare Pull Requests helfen dem Projekt gleichermaßen.
Bitte beachte den [Verhaltenskodex](CODE_OF_CONDUCT.md).

## Fragen, Fehler und Wünsche

- Fragen und Ideen: [Discussions](https://github.com/Kornhaas/Brick_Manager/discussions).
- Reproduzierbare Fehler und konkrete Verbesserungen: die
  [Issue-Vorlagen](https://github.com/Kornhaas/Brick_Manager/issues/new/choose).
- Sicherheitslücken: ausschließlich den privaten Meldeweg aus der
  [Sicherheitsrichtlinie](../SECURITY.md) verwenden.

Beschreibe Ziel, Schritte, erwartetes und tatsächliches Ergebnis sowie Version
oder Commit und Browser. Screenshots und kurze bereinigte Protokolle helfen.
Keine Tokens, Passwörter, `.env`, Sammlungssicherungen oder privaten Adressen
in öffentliche Beiträge aufnehmen.

## Entwicklung und Daten

Python 3.12 und Poetry verwenden. Einrichtung und Befehle stehen in
[Entwicklung](guides/development.md), [Tests](guides/testing.md) und
[Qualitätswerkzeugen](reference/quality-tooling.md). Der App-Start kann
Migrationen und Hintergrundaufgaben auslösen. Eine erreichbare Sammlung ist
auch unter localhost keine Testdatenbank. Tests verwenden die isolierte
Testanwendung; realistische Datenprüfungen ausschließlich mit einer entbehrlichen
Kopie. [Produktivgrenze](reference/configuration.md#produktivdatenbank) beachten.

## Pull Requests

1. Bei größeren Änderungen zuerst Problem und Ziel in einem Issue abstimmen.
2. Einen eigenen Branch anlegen und Änderungen auf ein nachvollziehbares Thema
   begrenzen. Fremde Änderungen erhalten.
3. Flask-/Jinja-/Service-Grenzen und bestehende Formular-, JSON- und
   Datenverträge beachten. Datenmigrationen ausdrücklich dokumentieren.
4. Neue Oberflächentexte auf Deutsch verfassen und das
   [UI-Konzept](architecture/ui-design-system.md) verwenden. Tastatur, Mobilansicht,
   Lade-, Leer- und Fehlerzustände prüfen. Katalogdaten und technische Kennungen
   behalten ihre ursprüngliche Schreibweise; allgemeiner Produktbegriff ist
   [Bricks](reference/terminology.md).
5. Fehler mit aussagekräftigen Regressionen absichern. Relevante Tests sowie
   Ruff und Formatprüfung ausführen; bei übergreifenden Änderungen die gesamte
   Suite. Tatsächlich ausgeführte Prüfungen und Grenzen im PR benennen.
6. Betroffene Dokumentation im selben Change und einen datierten Ergebnisnachweis
   im [Logbuch](logbook.md) ergänzen. Git-Hooks aktiviert lassen.

Commitnachrichten folgen Conventional Commits, etwa
`fix(ui): preserve filters after saving`. Der englische Beschreibungsteil ist
konkret, im Imperativ und höchstens 50 Zeichen lang. Erlaubte Typen und Details
stehen in [AGENTS.md](../AGENTS.md#commit-messages).

Eine PR-Freigabe oder ein erfolgreicher Image-Build ist keine Erlaubnis für
einen Produktionsneustart, einen echten Abgleich oder Änderungen an Live-Daten.

## Lizenz

Der Quellcode steht unter der [MIT-Lizenz](../LICENSE). Rechte an externen
Katalogdaten, Bildern, Marken und Abhängigkeiten richten sich weiterhin nach
deren jeweiligen Bedingungen. Lade nur Inhalte hoch, die du teilen darfst.
