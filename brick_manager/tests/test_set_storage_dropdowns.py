"""Physical coordinates are paired dropdowns and preserve unrelated inventory."""

import pytest
from models import User_Set, db

from brick_manager.tests.test_set_detail import inventory, seed_set_copies


@pytest.fixture
def copies():
    return seed_set_copies()


def test_paired_dropdowns_save_bottom_coordinates_and_clear(client, copies):
    first, second = copies
    before = inventory(first)
    page = client.get(first.path).text
    assert '<select id="detail-storage-tower"' in page
    assert '<select id="detail-storage-position"' in page
    assert 'type="text" maxlength="120"' not in page
    assert "Position 1 steht ganz unten" in page
    result = client.post(
        first.path, json={"storage_tower": "28", "storage_position": "1"}
    )
    assert result.status_code == 200
    assert result.json["values"]["storage_tower"] == "28"
    assert result.json["values"]["storage_position"] == "1"
    assert (
        db.session.get(User_Set, first.id).storage_location
        == "Turm 28 / Position 01 von unten"
    )
    assert db.session.get(User_Set, second.id).storage_location is None
    assert inventory(first) == before
    result = client.post(first.path, json={"storage_tower": "", "storage_position": ""})
    assert result.status_code == 200
    assert db.session.get(User_Set, first.id).storage_location == ""


@pytest.mark.parametrize(
    "fields",
    [
        {"storage_tower": "1"},
        {"storage_position": "1"},
        {"storage_tower": "", "storage_position": "1"},
        {"storage_tower": "legacy", "storage_position": "legacy"},
        {"storage_tower": True, "storage_position": "1"},
        {"storage_tower": None, "storage_position": "1"},
        {"storage_tower": "1", "storage_position": "1001"},
        {"storage_tower": "1", "storage_position": "0"},
        {"storage_tower": "x", "storage_position": "1"},
        {
            "storage_tower": "1",
            "storage_position": "1",
            "storage_location": "somewhere",
        },
    ],
)
def test_invalid_pair_rejects_complete_edit(client, copies, fields):
    first, _ = copies
    before = inventory(first)
    response = client.post(first.path, json={**fields, f"part_id_{first.regular}": 5})
    assert response.status_code == 400
    assert set(response.json["field_errors"]) <= {"storage_tower", "storage_position"}
    assert inventory(first) == before
    assert db.session.get(User_Set, first.id).storage_location is None


def test_plain_form_preserves_custom_location_and_can_replace_it(client, copies):
    first, _ = copies
    copy = db.session.get(User_Set, first.id)
    copy.storage_location = "Regal <A>"
    db.session.commit()
    page = client.get(first.path).text
    assert "Regal &lt;A&gt;" in page
    result = client.post(
        first.path,
        data={
            "storage_tower": "legacy",
            "storage_position": "legacy",
            f"part_id_{first.regular}": "2",
        },
    )
    assert result.status_code == 303
    assert copy.storage_location == "Regal <A>"
    result = client.post(
        first.path, data={"storage_tower": "2", "storage_position": "3"}
    )
    assert result.status_code == 303
    assert copy.storage_location == "Turm 02 / Position 03 von unten"


def test_dropdowns_grow_and_shared_physical_box_is_allowed(client, copies):
    first, second = copies
    for copy in [first, second]:
        assert (
            client.post(
                copy.path, json={"storage_tower": "29", "storage_position": "15"}
            ).status_code
            == 200
        )
    page = client.get(first.path).text
    assert ">Turm 30</option>" in page
    assert ">Position 16</option>" in page
    assert [db.session.get(User_Set, c.id).storage_location for c in copies] == [
        "Turm 29 / Position 15 von unten"
    ] * 2


def test_invalid_huge_form_coordinate_is_reported_without_server_error(client, copies):
    response = client.post(
        copies[0].path, data={"storage_tower": "9" * 5000, "storage_position": "1"}
    )
    assert response.status_code == 400
    assert "gültige Auswahl" in response.text
