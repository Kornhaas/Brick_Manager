"""Physical set-box labels belong to one copy and preserve its inventory."""

import pytest
from models import User_Set, db

from brick_manager.tests.test_set_detail import inventory, seed_set_copies


@pytest.fixture
def copies():
    return seed_set_copies()


def test_set_location_can_be_saved_searched_and_cleared(client, copies):
    first, second = copies
    before = inventory(first)
    saved = client.post(first.path, json={"storage_location": "  Turm B · Ebene 3  "})
    assert saved.status_code == 200
    assert saved.json["values"]["storage_location"] == "Turm B · Ebene 3"
    assert inventory(first) == before
    assert db.session.get(User_Set, second.id).storage_location is None
    detail = client.get(first.path).text
    assert 'name="storage_tower"' in detail
    assert 'name="storage_position"' in detail
    assert "Bisheriger Lagerplatz: Turm B · Ebene 3" in detail
    listing = client.get("/set_maintain?q=Turm+B").text
    assert f'id="set-box-{first.id}"' in listing
    assert f'id="set-box-{second.id}"' not in listing
    assert "Turm B · Ebene 3" in listing
    missing = client.get(f"/missing_parts?box_id={first.id}").text
    assert "Setbox: Turm B · Ebene 3" in missing
    cleared = client.post(first.path, json={"storage_location": ""})
    assert cleared.status_code == 200
    assert db.session.get(User_Set, first.id).storage_location == ""


@pytest.mark.parametrize(
    "value", [None, 42, True, [], "x" * 121, "Turm\nA", "Ort\x00A"]
)
def test_invalid_location_rejects_entire_edit(client, copies, value):
    first, _ = copies
    before = inventory(first)
    response = client.post(
        first.path, json={"storage_location": value, f"part_id_{first.regular}": 5}
    )
    assert response.status_code == 400
    assert "storage_location" in response.json["field_errors"]
    assert inventory(first) == before
    assert db.session.get(User_Set, first.id).storage_location is None


def test_set_location_is_escaped_in_form_and_list(client, copies):
    first, _ = copies
    saved = client.post(
        first.path, json={"storage_location": '<img src=x onerror="alert(1)">'}
    )
    assert saved.status_code == 200
    for path in (first.path, "/set_maintain", "/missing_parts"):
        page = client.get(path).text
        assert "&lt;img src=x onerror=" in page
        assert '<img src=x onerror="alert(1)">' not in page
