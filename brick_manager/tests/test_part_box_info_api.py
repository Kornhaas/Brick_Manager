import pytest
from models import PartStorage, StorageUnit, db

BASE = "/api/v1/set-locations/part-boxes"
HEADERS = {"Authorization": "Bearer parts-test"}
ADDRESS = {"location": "Regal A", "level": "Mitte", "box": "07"}


@pytest.fixture
def inventory(app, monkeypatch):
    monkeypatch.setitem(app.config, "BRICK_MANAGER_SET_LOCATION_API_KEY", "parts-test")
    db.session.add_all(
        [
            StorageUnit(id=1, label="Drawer"),
            StorageUnit(id=2, label="A", host_unit_id=1),
            PartStorage(
                part_num="3001", color_id=0, quantity=3, storage_unit_id=1, **ADDRESS
            ),
            PartStorage(part_num="3001", color_id=0, quantity=2, storage_unit_id=1),
            PartStorage(
                part_num="3001", color_id=None, quantity=None, storage_unit_id=1
            ),
            PartStorage(part_num="3001", color_id=None, quantity=4, storage_unit_id=1),
            PartStorage(part_num="3001", color_id=0, quantity=8, **ADDRESS),
        ]
    )
    db.session.commit()


def test_box_addresses_and_access(client, inventory):
    result = client.get(BASE + "/1", headers=HEADERS).json
    assert result["child_units"] == [{"unit_id": 2, "label": "A"}]
    unknown, black = result["items"]
    assert (
        unknown["quantity"],
        unknown["known_quantity"],
        unknown["unknown_rows"],
    ) == (None, 4, 1)
    assert (black["quantity"], black["color_id"]) == (5, 0)
    assert client.get(BASE + "/2", headers=HEADERS).json["items"] == []
    assert client.get(BASE + "/3", headers=HEADERS).status_code == 404
    assert client.get(BASE + "/1").status_code == 401
    assert (
        client.get(BASE + "/legacy", query_string=ADDRESS, headers=HEADERS).json[
            "items"
        ][0]["quantity"]
        == 8
    )
    for path in (
        "/legacy?box=07",
        "/1?box=07",
        "/legacy?location=A&level=L&box=1&box=2",
    ):
        assert client.get(BASE + path, headers=HEADERS).status_code == 400


def test_observations_preserve_counts_and_color_identity(client, inventory):
    observations = [
        {"part_num": "3001", "color_id": 0, "quantity": 0},
        {"part_num": "3001", "color_id": None, "quantity": 3},
        {"part_num": "3002", "color_id": 0, "quantity": 1},
    ]
    path = BASE + "/1/reconcile"
    response = client.post(path, headers=HEADERS, json={"observations": observations})
    assert response.status_code == 200
    rows = response.json["observations"]
    assert [row["status"] for row in rows] == [
        "different",
        "quantity_unknown",
        "not_recorded",
    ]
    assert [row["difference"] for row in rows] == [-5, None, None]
    assert response.json["unobserved"] == []
    response = client.post(path, headers=HEADERS, json={"observations": []})
    assert [row["quantity"] for row in response.json["unobserved"]] == [None, 5]
    duplicate = [observations[0], observations[0]]
    for invalid in (
        duplicate,
        [{**observations[0], "quantity": True}],
        [None],
        observations * 200,
    ):
        assert (
            client.post(
                path, headers=HEADERS, json={"observations": invalid}
            ).status_code
            == 400
        )
    response = client.post(
        BASE + "/legacy/reconcile",
        headers=HEADERS,
        query_string=ADDRESS,
        json={"observations": [{**observations[0], "quantity": 8}]},
    )
    assert response.json["observations"][0]["status"] == "match"
