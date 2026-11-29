# Sicherheitsrichtlinie

## Eine Sicherheitslücke melden

Bitte nutze [privat eine Sicherheitslücke melden](https://github.com/Kornhaas/Brick_Manager/security/advisories/new).
Falls der private GitHub-Meldeweg nicht verfügbar ist, kontaktiere Holger
Kornhaas unter [Holger@Kornhaas.net](mailto:Holger@Kornhaas.net).
Keine ausnutzbaren Details, Tokens, Sammlungssicherungen oder persönlichen Daten
in öffentliche Issues aufnehmen. Beschreibe betroffenen Commit, Voraussetzungen,
Auswirkung und eine minimale Reproduktion mit künstlichen Daten. Eine feste
Antwort- oder Behebungsfrist wird nicht zugesagt.

## Unterstützter Stand und Geltungsbereich

Sicherheitskorrekturen werden auf dem aktuellen `main` gepflegt. Für ältere
Commits oder Images besteht keine eigenständige Wartungszusage. Bitte den
betroffenen Stand genau nennen. Die Richtlinie umfasst Flask-Routen, Browser-UI,
`/api/v1`, Integrationen, Dateiverarbeitung, Datenhaltung und Image-Build.

Sammlungsdaten, Zugangsdaten und lokale Dateien sind schützenswerte Werte.
Unvertrauenswürdige Eingaben dürfen keine unberechtigten Schreibzugriffe,
Pfadüberschreitungen, ausgehenden internen Zugriffe oder ausführbare Inhalte
ermöglichen. Der API-Bearer-Key schützt nicht automatisch die Weboberfläche.
Eine Umgebung namens localhost ist keine Erlaubnis, produktive Daten zu ändern.

Systemgrenzen, bekannte Einschränkungen und Hinweise zur Bewertung stehen in
der gepflegten [Sicherheitsreferenz](docs/reference/security-policy.md).
Diese Richtlinie erteilt keine Erlaubnis zu Tests an fremden oder produktiven
Systemen und legt keine pauschalen Ausnahmen für erreichbare Schwachstellen fest.
