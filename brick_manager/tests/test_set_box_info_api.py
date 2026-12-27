"""Verify physical-copy details and the separation of main and spare deficits."""

import pytest
from models import User_Parts, User_Set, UserMinifigurePart, db
from sqlalchemy import update

from brick_manager.tests.test_set_detail import seed_set_copies
from brick_manager.tests.test_set_location_api import HEADERS, KEY, URL


@pytest.fixture(autouse=True)
def enable_box_info(app, monkeypatch):
    monkeypatch.setitem(app.config, "BRICK_MANAGER_SET_LOCATION_API_KEY", KEY)


def test_missing_quantities_are_per_copy_and_inventory_row(client):
    first, second = seed_set_copies()
    box = db.session.get(User_Set, first.id)
    box.storage_location = "Turm 28 / Position 04 von unten"
    # Main and spare can be the same physical part and color.
    spare = db.session.get(User_Parts, first.spare)
    spare.part_num = "3001"
    spare.have_quantity = 0
    fig = db.session.get(UserMinifigurePart, first.minifig)
    fig_spare = UserMinifigurePart(
        user_set_id=first.id,
        minifigure_id=fig.minifigure_id,
        part_num=fig.part_num,
        color_id=fig.color_id,
        quantity=3,
        have_quantity=1,
        is_spare=True,
    )
    db.session.add(fig_spare)
    db.session.commit()
    # Some existing inventories have a NULL counted quantity.
    db.session.execute(
        update(UserMinifigurePart)
        .where(UserMinifigurePart.id == first.minifig)
        .values(have_quantity=None)
    )
    db.session.commit()

    response = client.get(f"{URL}/boxes/{first.id}", headers=HEADERS)
    assert response.status_code == 200
    data = response.json
    assert data["box_id"] == first.id
    assert (data["tower"], data["position"]) == (28, 4)
    assert data["set_name"] == "Explorer & Research" and data["inventory_recorded"]
    main = data["missing_parts"]["main"]
    assert main["quantity"] == 6
    assert [(p["source"], p["id"], p["missing_quantity"]) for p in main["items"]] == [
        ("set", first.regular, 4),
        ("minifigure", first.minifig, 2),
    ]
    assert main["items"][0] == {
        "source": "set",
        "id": first.regular,
        "minifigure_id": None,
        "part_num": "3001",
        "name": "Brick 2 x 4",
        "color_id": 5,
        "color": "Red",
        "required_quantity": 5,
        "have_quantity": 1,
        "missing_quantity": 4,
    }
    assert main["items"][1]["minifigure_id"] == fig.minifigure_id
    assert main["items"][1]["have_quantity"] == 0
    spare_group = data["missing_parts"]["spare"]
    assert spare_group["quantity"] == 3
    assert [(p["source"], p["id"]) for p in spare_group["items"]] == [
        ("set", first.spare),
        ("minifigure", fig_spare.id),
    ]
    other = client.get(f"{URL}/boxes/{second.id}", headers=HEADERS).json
    assert other["missing_parts"]["main"]["quantity"] == 3
    assert other["missing_parts"]["spare"] == {"quantity": 0, "items": []}


def test_sealed_and_uncounted_boxes_are_identifiable(client):
    first, _ = seed_set_copies()
    box = db.session.get(User_Set, first.id)
    box.status = "sealed"
    empty = User_Set(set_num=box.set_num, storage_location="Werkbank")
    db.session.add(empty)
    db.session.commit()
    empty_groups = {kind: {"quantity": 0, "items": []} for kind in ("main", "spare")}
    sealed = client.get(f"{URL}/boxes/{first.id}", headers=HEADERS).json
    assert sealed["status"] == "sealed" and sealed["inventory_recorded"]
    assert sealed["missing_parts"] == empty_groups
    uncounted = client.get(f"{URL}/boxes/{empty.id}", headers=HEADERS).json
    assert uncounted["storage_location"] == "Werkbank"
    assert uncounted["tower"] is None and uncounted["position"] is None
    assert uncounted["inventory_recorded"] is False
    assert uncounted["missing_parts"] == empty_groups


def test_box_info_requires_authentication_and_valid_box(client):
    url = f"{URL}/boxes"
    assert client.get(f"{url}/1").status_code == 401
    missing = client.get(f"{url}/1", headers=HEADERS)
    assert missing.status_code == 404 and missing.json["code"] == "box_not_found"
    assert client.get(f"{url}/0", headers=HEADERS).status_code == 400
    assert client.get(f"{url}/{2**63}", headers=HEADERS).status_code == 400
