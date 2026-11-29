"""German product text must not change catalog data or machine contracts."""

import json
import re
from html import unescape
from html.parser import HTMLParser

import pytest
from services.ui_text_service import ui_location, ui_text

from brick_manager.tests.test_app_shell import PAGES
from brick_manager.tests.test_set_detail import seed_set_copies


@pytest.mark.parametrize("path", PAGES)
def test_workspaces_use_german_product_language(
    client, app, tmp_path, monkeypatch, path
):
    seed_set_copies()
    monkeypatch.setitem(app.config, "INSTRUCTIONS_FOLDER", str(tmp_path))
    response = client.get(path)
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert '<html lang="de">' in html
    assert 'aria-label="Hauptnavigation"' in html
    assert "Zum Hauptinhalt springen" in html
    assert "Mit Rebrickable abgleichen" in html
    for english in (
        "Your User Sets",
        "Set Maintenance",
        "Apply filters",
        "Toggle navigation",
    ):
        assert english not in html


class Options(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.inside = False
        self.value = None
        self.labels = {}
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "select":
            self.inside = attrs.get("id") == "status-filter"
        if tag == "option" and self.inside:
            self.value = attrs["value"]

    def handle_endtag(self, tag):
        if tag == "option":
            self.value = None
        if tag == "select":
            self.inside = False

    def handle_data(self, text):
        if self.value is not None and text.strip():
            self.labels[self.value] = text.strip()


def test_german_status_labels_keep_existing_filter_values_and_catalog_names(client):
    seed_set_copies()
    html = client.get("/set_maintain?status=unknown").get_data(as_text=True)
    assert Options(html).labels == {
        "": "Alle Status",
        "unknown": "Unbekannt",
        "konvolut": "Konvolut",
        "assembled": "Aufgebaut",
        "sealed": "Originalverpackt",
        "complete": "Vollständig",
        "completenospareparts": "Vollständig (ohne Ersatzteile)",
        "missingparts": "Fehlteile",
    }
    assert "Explorer & Research" in unescape(html)
    detail = client.get("/set_maintain/1/details").get_data(as_text=True)
    assert "Brick 2 x 4" in detail
    assert re.search(r'value="unknown"[^>]*selected', detail)


@pytest.mark.parametrize(
    "value, expected",
    [
        (
            "Part ID abc-123 not found in database.",
            "Teilenummer abc-123 wurde nicht im Katalog gefunden.",
        ),
        (
            "Token is valid! Connected as user: Original Name",
            "Token ist gültig. Verbunden mit Konto: Original Name",
        ),
        (
            "Box 187 no longer matches these results.",
            "Box 187 passt nicht mehr zu diesen Filtern.",
        ),
        (
            "Downloading and extracting Part Categories",
            "Teilekategorien werden heruntergeladen und entpackt.",
        ),
        ("Regular Part", "Reguläres Teil"),
    ],
)
def test_legacy_messages_are_localized_at_the_presentation_boundary(value, expected):
    assert ui_text(value) == expected


@pytest.mark.parametrize(
    "value, expected",
    [
        ("Location: West Wing, Level: 1, Box: 7", "Ort: West Wing, Ebene: 1, Box: 7"),
        ("Location: Unknown, Level: Unknown, Box: Unknown", "Fundort ungeklärt"),
        ("Shelf named Unknown", "Shelf named Unknown"),
    ],
)
def test_address_values_are_preserved(value, expected):
    assert ui_location(value) == expected


def test_api_message_stays_compatible_and_browser_receives_the_german_catalog(client):
    response = client.post("/test_token")
    assert response.get_json()["message"] == "No token found to test"
    html = client.get("/token_management").get_data(as_text=True)
    embedded = re.search(
        r'<script type="application/json" id="ui-language">(.*?)</script>', html, re.S
    )
    catalog = json.loads(embedded[1])
    assert (
        catalog["messages"][response.get_json()["message"]]
        == "Kein gespeicherter Token zum Prüfen vorhanden."
    )
    assert "/static/js/ui_text.js" in html
