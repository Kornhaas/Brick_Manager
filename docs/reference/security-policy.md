# Sicherheitsgrenzen und Meldungen

Der verbindliche private Meldeweg und der unterstützte Stand stehen in
[SECURITY.md](../../SECURITY.md). Dieses Dokument ergänzt den Produktkontext;
es ist keine Freigabe für aktive Angriffe und kein neuer Sicherheits-Audit.

## System und vertrauenswürdige Grenzen

Brick Manager ist eine Flask-/Jinja-Anwendung mit lokaler SQLite-Sammlung,
Dateiablage und optionalen externen Diensten. Sie ist für eine kontrollierte
private Umgebung vorgesehen. Die Desktop-API verlangt einen konfigurierten
Bearer-Key; dieser Mechanismus gilt nicht für die Browser-Routen. Öffentlich
erreichbare Installationen benötigen einen geeigneten vorgeschalteten Zugriffsschutz
und HTTPS. Maßgeblich sind [Konfiguration](configuration.md) und
[Referenzarchitektur](../architecture/reference-architecture.md).

Zu berücksichtigen sind Eingaben aus Formularen, JSON und URLs, Uploads,
Dateinamen und Bildadressen, importierte Katalogdaten und externe Antworten.
Die Vertrauenswürdigkeit einer Quelle ersetzt keine Prüfung am jeweiligen
Verarbeitungsschritt. Tokens, Passwörter, Sammlungsdaten, Sicherungen und
lokale Dateien dürfen nicht unbeabsichtigt offengelegt werden.

## Sicherheitsanforderungen

- Schreibzugriffe müssen die Authentifizierungs- und CSRF-Verträge ihrer
  jeweiligen Route beachten. Die Lager-API prüft ihr Sitzungs-CSRF-Token;
  daraus folgt kein projektweiter CSRF-Schutz aller gewachsenen Browser-Routen.
- Client-API-Zugriff ohne gültigen konfigurierten Key wird verweigert. Es gibt
  keine Behauptung einer Mandantentrennung oder einer allgemeinen Benutzerverwaltung.
- HTML-/DOM-Ausgabe behandelt Nutzereingaben und Katalogtexte als Daten;
  dateibasierte Zugriffe bleiben innerhalb der vorgesehenen Ablage.
- Ausgehende Bild-/Integrationszugriffe müssen zu ihrem geprüften Host-,
  Timeout-, Größen- und Weiterleitungsvertrag passen. Katalogfelder sind
  keine generelle Erlaubnis für interne Netzwerkzugriffe.
- Migrationen und Mengenänderungen erhalten konsistente Sammlungsdaten.
  Reproduktion und Verifikation verwenden isolierte Datenbanken und Dateien.

## Befunde und Schweregrad

Sinnvolle Meldungen nennen einen erreichbaren Eingang, die überquerte Grenze,
Voraussetzungen und konkrete Auswirkungen. Beispielsweise sind unberechtigte
Datenänderung, Zugangsdatenabfluss, Pfadüberschreitung und ausführbare
unvertrauenswürdige Inhalte relevant. Der Schweregrad hängt von tatsächlicher
Erreichbarkeit und Wirkung ab; ein Bibliotheksbefund allein beweist noch keine
Ausnutzbarkeit. Fehlende öffentliche Exposition ist keine pauschale Ausnahme
für Fehler, die über reale Importe oder Browser-Abläufe erreichbar sind.

Es sind keine weiteren Befundklassen pauschal ausgeschlossen und keine neuen
Risiken als akzeptiert erklärt. Automatische Scans ersetzen keine Prüfung der
Anwendungsgrenzen. Der Docker-Security-Scan erfolgt derzeit nach dem Registry-Push;
ein Scanfehler verhindert daher nicht rückwirkend dessen Veröffentlichung.
Siehe [Docker-Betrieb](../guides/docker.md#sicherheitsupdates-des-images).
