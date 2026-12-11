"""German presentation of legacy messages without changing API or catalog values."""

import re

from flask import Flask

STATUS_LABELS = {
    "unknown": "Unbekannt",
    "konvolut": "Konvolut",
    "assembled": "Aufgebaut",
    "sealed": "Originalverpackt",
    "complete": "Vollständig",
    "completenospareparts": "Vollständig (ohne Ersatzteile)",
    "missingparts": "Fehlteile",
}

MESSAGES = {
    "Please enter both username and password.": "Bitte gib Benutzername und Passwort ein.",
    "Failed to fetch": "Die Verbindung ist fehlgeschlagen. Bitte versuche es erneut.",
    "Load failed": "Die Verbindung ist fehlgeschlagen. Bitte versuche es erneut.",
    "NetworkError when attempting to fetch resource.": "Die Verbindung ist fehlgeschlagen. Bitte versuche es erneut.",
    "Regular Part": "Reguläres Teil",
    "Minifigure Part": "Minifigurenteil",
    "Failed to update User_Set.": "Die Setkopie konnte nicht aktualisiert werden.",
    "Failed to delete User Set.": "Die Setkopie konnte nicht gelöscht werden.",
    "Import queued": "Katalogimport vorgemerkt.",
    "Checking database tables": "Katalogtabellen werden geprüft.",
    "All catalog files imported successfully": "Alle Katalogdateien wurden importiert.",
    "Applying the prepared catalog": "Der vorbereitete Katalog wird übernommen.",
    "Another catalog import is already running": "Ein anderer Katalogimport läuft bereits.",
    "Import could not be started": "Der Katalogimport konnte nicht gestartet werden.",
    "Import failed; the prepared catalog was not completed": "Der Katalogimport konnte nicht abgeschlossen werden.",
    "Import failed. Existing data for the current file was preserved.": "Import fehlgeschlagen. Die bisherigen Daten der aktuellen Datei bleiben erhalten.",
    "Sealed": "Originalverpackt",
    "Assembled": "Aufgebaut",
    "Missing parts": "Fehlteile",
    "Complete": "Vollständig",
    "Complete, no spares": "Vollständig (ohne Ersatzteile)",
    "Unknown": "Unbekannt",
    "Unknown Category": "Unbekannte Kategorie",
    "Not Specified": "Nicht angegeben",
    "Available": "Verfügbar",
    "Not Available": "Nicht verfügbar",
    "Missing Parts": "Fehlteile",
    "Missing Minifigure Parts": "Fehlende Minifigurenteile",
    "Konvolut Parts": "Konvolut-Teile",
    "Konvolut Minifigure Parts": "Konvolut-Minifigurenteile",
    "Part ID cannot be empty.": "Bitte gib eine Teilenummer ein.",
    "Location, Level, and Box must be numeric.": "Ort, Ebene und Box müssen Zahlen sein.",
    "No valid part numbers to add.": "Keine gültigen Teilenummern zum Zuordnen gefunden.",
    "Unable to save part storage.": "Die Lagerortzuordnung konnte nicht gespeichert werden.",
    "Unable to load part-location data.": "Die Lagerorte konnten nicht geladen werden.",
    "Unable to load parts for this category.": "Die Teile dieser Kategorie konnten nicht geladen werden.",
    "Please enter a set number.": "Bitte gib eine Setnummer ein.",
    "Set number is required.": "Bitte gib eine Setnummer ein.",
    "Invalid set status.": "Bitte wähle einen gültigen Setstatus.",
    "An error occurred while adding the set.": "Das Set konnte nicht hinzugefügt werden.",
    "No file part": "Bitte wähle ein Bild aus.",
    "No selected file": "Bitte wähle ein Bild aus.",
    "Unable to save the uploaded file": "Das hochgeladene Bild konnte nicht gespeichert werden.",
    "Invalid result structure or no items found": "Keine verwertbaren Erkennungsergebnisse gefunden.",
    "Allowed file types are png, jpg, jpeg, gif": "Erlaubte Bildformate: PNG, JPG, JPEG und GIF.",
    "Username and password are required": "Benutzername und Passwort werden benötigt.",
    "Invalid username or password": "Benutzername oder Passwort ist ungültig.",
    "Invalid username or password.": "Benutzername oder Passwort ist ungültig.",
    "Token generated and saved successfully!": "Token erzeugt und gespeichert.",
    "Token generated and stored successfully!": "Token erzeugt und gespeichert.",
    "Invalid response from Rebrickable API": "Rebrickable hat keine gültige Antwort geliefert.",
    "Rebrickable API key not configured. Please contact administrator.": "Der Rebrickable-API-Key ist nicht eingerichtet. Bitte prüfe die Konfiguration.",
    "Token deleted successfully!": "Token gelöscht.",
    "No token found to delete": "Kein gespeicherter Token zum Löschen vorhanden.",
    "No token found to test": "Kein gespeicherter Token zum Prüfen vorhanden.",
    "Rebrickable API key not configured": "Der Rebrickable-API-Key ist nicht eingerichtet.",
    "Timeout connecting to Rebrickable API": "Zeitüberschreitung bei der Verbindung zu Rebrickable.",
    "Network error connecting to Rebrickable API": "Rebrickable ist derzeit nicht erreichbar.",
    "Error generating token": "Der Token konnte nicht erzeugt werden.",
    "Error deleting token": "Der Token konnte nicht gelöscht werden.",
    "Error testing token": "Der Token konnte nicht geprüft werden.",
    "All fields are required": "Bitte fülle alle Felder aus.",
    "Invalid quantity": "Bitte gib eine gültige ganze Menge ein.",
    "Quantity cannot be negative": "Die Menge darf nicht negativ sein.",
    "Quantity cannot exceed needed amount": "Die Menge darf den Bedarf nicht überschreiten.",
    "Unable to update quantity.": "Die Menge konnte nicht gespeichert werden.",
    "Unable to save storage location.": "Der Lagerort konnte nicht gespeichert werden.",
    "Storage location deleted successfully": "Lagerortzuordnung gelöscht.",
    "Storage location not found": "Der Lagerort wurde nicht gefunden.",
    "Unable to delete storage location.": "Der Lagerort konnte nicht gelöscht werden.",
    "Locations saved successfully!": "Lagerorte gespeichert.",
    "Location deleted successfully!": "Lagerortzuordnung gelöscht.",
    "Part not found in storage": "Für dieses Teil wurde kein Lagerort gefunden.",
    "An error occurred while deleting location.": "Die Lagerortzuordnung konnte nicht gelöscht werden.",
    "An error occurred while saving locations.": "Die Lagerorte konnten nicht gespeichert werden.",
    "Part number is required": "Bitte gib eine Teilenummer ein.",
    "Set image unavailable. The PDF contains a placeholder.": "Das Setbild ist nicht verfügbar. Das PDF enthält ein Platzhalterbild.",
    "No missing parts found": "Keine Fehlteile gefunden.",
    "No changes needed": "Keine Änderungen erforderlich.",
    "All parts are already synced": "Alle Teile sind bereits abgeglichen.",
    "An internal error occurred while loading this page.": "Die Seite konnte nicht geladen werden.",
}

for _name, _label in {
    "Part Categories": "Teilekategorien",
    "Colors": "Farben",
    "Parts": "Teile",
    "Part Relationships": "Teilebeziehungen",
    "Elements": "Elemente",
    "Themes": "Themen",
    "Sets": "Sets",
    "Minifigs": "Minifiguren",
    "Inventories": "Inventare",
    "Inventory Parts": "Inventarteile",
    "Inventory Sets": "Inventarsets",
    "Inventory Minifigs": "Inventarminifiguren",
}.items():
    MESSAGES[_name] = _label
    MESSAGES[f"Downloading and extracting {_name}"] = (
        f"{_label} werden heruntergeladen und entpackt."
    )
    MESSAGES[f"Importing {_name}"] = f"{_label} werden importiert."

# Capture only message parameters; preserve user/catalog strings inside them.
PATTERNS = [
    (
        r"^Box (\d+) no longer matches these results\.$",
        "Box {0} passt nicht mehr zu diesen Filtern.",
    ),
    (
        r"^Box (\d+) is now on another results page\.$",
        "Box {0} befindet sich jetzt auf einer anderen Ergebnisseite.",
    ),
    (r"^User Set for (.+) updated successfully\.$", "Setkopie {0} aktualisiert."),
    (r"^User Set for (.+) deleted successfully\.$", "Setkopie {0} gelöscht."),
    (
        r"^Part ID (.+) not found in database\.$",
        "Teilenummer {0} wurde nicht im Katalog gefunden.",
    ),
    (
        r"^Storage location for Part ID (.+) not found in database\.$",
        "Für Teilenummer {0} ist noch kein Lagerort zugeordnet.",
    ),
    (r"^Set (.+) not found\.$", "Set {0} wurde nicht gefunden."),
    (
        r"^Set (.+) is already saved (\d+) time\(s\)\. Search for it again and confirm if you want to add another copy\.$",
        "Set {0} ist bereits {1}-mal vorhanden. Suche es erneut und bestätige, dass du eine weitere Kopie hinzufügen möchtest.",
    ),
    (
        r"^Token is valid! Connected as user: (.+)$",
        "Token ist gültig. Verbunden mit Konto: {0}",
    ),
    (r"^Rebrickable API error: (\d+)$", "Rebrickable meldet einen Fehler (HTTP {0})."),
    (r"^Token test failed: (\d+)$", "Tokenprüfung fehlgeschlagen (HTTP {0})."),
]


def ui_text(value: object, fallback: str | None = None) -> str:
    """Translate authored messages only, never arbitrary catalog content."""
    text = str(value) if value is not None else ""
    if text in MESSAGES:
        return MESSAGES[text]
    for pattern, replacement in PATTERNS:
        match = re.fullmatch(pattern, text)
        if match:
            return replacement.format(*match.groups())
    return text if fallback is None else fallback


def ui_location(value: object) -> str:
    """Localize generated location captions while leaving address values intact."""
    text = str(value) if value else "Fundort ungeklärt"
    if text in {"Not Specified", "Location: Unknown, Level: Unknown, Box: Unknown"}:
        return "Fundort ungeklärt"
    return re.sub(r"^Location: ", "Ort: ", text).replace(", Level: ", ", Ebene: ", 1)


def register_ui_language(app: Flask) -> None:
    """Provide the same status/message catalog to Jinja and browser controllers."""
    app.jinja_env.filters.update(ui_text=ui_text, ui_location=ui_location)
    app.jinja_env.globals.update(
        ui_status_labels=STATUS_LABELS,
        ui_language={
            "messages": MESSAGES,
            "patterns": PATTERNS,
            "statuses": STATUS_LABELS,
        },
    )
