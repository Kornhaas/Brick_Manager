"""Contract tests for the authenticated desktop-client API."""

from __future__ import annotations

import pytest
from models import (
    PartStorage,
    RebrickableColors,
    RebrickablePartCategories,
    RebrickablePartRelationships,
    RebrickableParts,
    RebrickableSets,
    RebrickableThemes,
    StorageLocation,
    StoragePlacement,
    StorageUnit,
    User_Parts,
    User_Set,
    db,
)

API_KEY = "test-client-api-key"
HEADERS = {"Authorization": f"Bearer {API_KEY}"}


@pytest.fixture
def part_records(app):
    category = RebrickablePartCategories(name="Brick")
    theme = RebrickableThemes(name="Test theme")
    color = RebrickableColors(id=5, name="Red", rgb="C91A09", is_trans=False)
    db.session.add_all([category, theme, color])
    db.session.flush()

    part = RebrickableParts(
        part_num="3001",
        name="Brick 2 x 4",
        part_cat_id=category.id,
        part_img_url="https://example.test/3001.png",
    )
    template_set = RebrickableSets(
        set_num="10497-1",
        name="Galaxy Explorer",
        year=2022,
        theme_id=theme.id,
        num_parts=1000,
        img_url="https://example.test/10497.png",
    )
    db.session.add_all([part, template_set])
    db.session.flush()

    user_set = User_Set(set_num=template_set.set_num)
    db.session.add(user_set)
    db.session.flush()
    user_part = User_Parts(
        part_num=part.part_num,
        color_id=color.id,
        quantity=12,
        have_quantity=8,
        user_set_id=user_set.id,
    )
    storage = PartStorage(
        part_num=part.part_num,
        color_id=color.id,
        location="Shelf A",
        level="2",
        box="B-07",
        notes="red parts",
    )
    db.session.add_all([user_part, storage])
    db.session.commit()
    return {
        "part": part,
        "user_set": user_set,
        "user_part": user_part,
        "storage": storage,
    }


def test_client_api_requires_bearer_key(client):
    response = client.get("/api/v1/parts/3001")
    assert response.status_code == 401


def test_scanner_suggests_first_gap_across_legacy_and_stacked_boxes(
    client, part_records
):
    legacy = part_records["storage"]
    legacy.location, legacy.level, legacy.box = "4", "2", "01"
    rack = StorageLocation(kind="rack", label="4")
    db.session.add(rack)
    db.session.flush()
    shelf = StorageLocation(kind="shelf", label="2", parent_id=rack.id)
    base = StorageUnit(label="2")
    stacked = StorageUnit(label="4")
    db.session.add_all([shelf, base, stacked])
    db.session.flush()
    db.session.add_all(
        [
            StoragePlacement(unit_id=base.id, shelf_id=shelf.id),
            StoragePlacement(
                unit_id=stacked.id, support_unit_id=base.id, relation_kind="stacked"
            ),
        ]
    )
    db.session.commit()

    url = "/api/v1/storage/next-box"
    assert client.get(url).status_code == 401
    assert client.get(url, headers=HEADERS).status_code == 400
    assert client.get(f"{url}?location=4&level=1", headers=HEADERS).json == {"box": "1"}
    response = client.get(f"{url}?location=4&level=2", headers=HEADERS)
    assert response.json == {"box": "3"}
    assert response.cache_control.no_store

    # Filling the gap must also skip the stacked box on the next lookup.
    legacy.box = "3"
    db.session.add(
        PartStorage(part_num=legacy.part_num, location="4", level="2", box="1")
    )
    db.session.commit()
    assert client.get(f"{url}?location=4&level=2", headers=HEADERS).json == {"box": "5"}


@pytest.mark.parametrize("label_format", ["avery_3657", "avery_3474"])
def test_scanner_assignment_marks_selected_format_and_is_retryable(
    client, part_records, label_format
):
    from services.label_queue_service import marks

    url = "/api/v1/parts/3001/storage/assignment"
    payload = dict(
        color_id=5,
        location="4",
        level="2",
        box="1",
        notes="",
        require_free=True,
        label_format=label_format,
    )
    assert client.put(url, json=payload).status_code == 401
    assert client.put(url, headers=HEADERS, json=payload).status_code == 200
    [mark] = marks()
    assert mark["target"] == {"location": "4", "level": "2", "box": "1"}
    assert mark["label_format"] == label_format
    assert mark["error"] is None
    assert client.put(url, headers=HEADERS, json=payload).status_code == 200
    assert marks() == [mark]
    assert not part_records["storage"].label_printed


def test_scanner_assignment_rejects_stale_suggestion_without_saving(
    client, part_records
):
    from services.label_queue_service import marks

    db.session.add(PartStorage(part_num="3001", location="4", level="2", box="01"))
    db.session.commit()
    response = client.put(
        "/api/v1/parts/3001/storage/assignment",
        headers=HEADERS,
        json=dict(
            color_id=5,
            location="4",
            level="2",
            box="1",
            require_free=True,
            label_format="avery_3657",
        ),
    )
    assert response.status_code == 409
    assert part_records["storage"].box == "B-07"
    assert not marks()


def test_client_api_rejects_wrong_key(client):
    response = client.get(
        "/api/v1/parts/3001", headers={"Authorization": "Bearer incorrect"}
    )
    assert response.status_code == 401


def test_client_api_fails_closed_without_configured_key(app, client):
    app.config["BRICK_MANAGER_CLIENT_API_KEY"] = ""
    response = client.get("/api/v1/parts/3001", headers=HEADERS)
    assert response.status_code == 503
    app.config["BRICK_MANAGER_CLIENT_API_KEY"] = API_KEY


def test_get_part_returns_authoritative_database_record(client, part_records):
    response = client.get("/api/v1/parts/3001", headers=HEADERS)
    assert response.status_code == 200
    assert response.json["name"] == "Brick 2 x 4"
    assert response.json["category_name"] == "Brick"


def test_get_sets_returns_real_missing_quantities(client, part_records):
    response = client.get("/api/v1/parts/3001/sets?color_id=5", headers=HEADERS)
    assert response.status_code == 200
    assert response.json["items"] == [
        {
            "part_id": part_records["user_part"].id,
            "user_set_id": part_records["user_part"].user_set_id,
            "box_id": part_records["user_set"].id,
            "set_num": "10497-1",
            "set_name": "Galaxy Explorer",
            "set_img_url": "https://example.test/10497.png",
            "needed": 12,
            "have": 8,
            "missing": 4,
            "color_id": 5,
            "color_name": "Red",
            "color_hex": "C91A09",
        }
    ]


def test_get_storage_returns_server_location_fields(client, part_records):
    response = client.get("/api/v1/parts/3001/storage?color_id=5", headers=HEADERS)
    assert response.status_code == 200
    item = response.json["items"][0]
    assert (item["location"], item["level"], item["box"]) == ("Shelf A", "2", "B-07")


def test_update_quantity_is_validated_and_clamped(client, part_records):
    invalid = client.put(
        f"/api/v1/user-parts/{part_records['user_part'].id}/quantity",
        headers=HEADERS,
        json={"have_quantity": -1},
    )
    assert invalid.status_code == 400

    response = client.put(
        f"/api/v1/user-parts/{part_records['user_part'].id}/quantity",
        headers=HEADERS,
        json={"have_quantity": 100},
    )
    assert response.status_code == 200
    assert response.json["have_quantity"] == 12
    assert response.json["missing"] == 0


def test_update_storage_writes_server_database(client, part_records):
    response = client.put(
        "/api/v1/parts/3001/storage",
        headers=HEADERS,
        json={"color_id": 5, "location": "Shelf C", "level": "1", "box": "C-02"},
    )
    assert response.status_code == 200
    assert response.json["location"] == "Shelf C"

    stored = db.session.get(PartStorage, part_records["storage"].id)
    assert stored.location == "Shelf C"
    assert stored.box == "C-02"


def test_update_storage_rejects_non_string_fields(client, part_records):
    response = client.put(
        "/api/v1/parts/3001/storage",
        headers=HEADERS,
        json={"location": ["not", "a", "string"]},
    )
    assert response.status_code == 400


def test_invalid_color_filter_is_rejected(client):
    response = client.get("/api/v1/parts/3001/sets?color_id=red", headers=HEADERS)
    assert response.status_code == 400


def test_offline_bricklink_alias(client, part_records):
    db.session.add(
        RebrickableParts(
            part_num="65096", name="Body", part_cat_id=part_records["part"].part_cat_id
        )
    )
    db.session.commit()
    response = client.get("/api/v1/parts/18929c02", headers=HEADERS)
    assert response.status_code == 200
    assert response.json["part_num"] == "65096"
    assert response.json["name"] == "Body"


@pytest.fixture
def bricklink_lookup(app, monkeypatch):
    from unittest.mock import Mock

    monkeypatch.setitem(app.config, "REBRICKABLE_TOKEN", "mock-key")
    get = Mock()
    monkeypatch.setattr("requests.get", get)
    get.return_value.status_code = 200
    return get


def test_bricklink_lookup(client, part_records, bricklink_lookup):
    bricklink_lookup.return_value.json.return_value = {
        "count": 1,
        "next": None,
        "results": [{"part_num": "3001", "external_ids": {"BrickLink": ["bl123"]}}],
    }
    assert client.get("/api/v1/parts/bl123").status_code == 401
    assert client.get("/api/v1/parts/3001", headers=HEADERS).status_code == 200
    bricklink_lookup.assert_not_called()
    response = client.get("/api/v1/parts/bl123", headers=HEADERS)
    assert response.json["part_num"] == "3001"
    assert response.json["name"] == "Brick 2 x 4"
    bricklink_lookup.assert_called_once_with(
        "https://rebrickable.com/api/v3/lego/parts/",
        params={"bricklink_id": "bl123", "inc_part_details": 1, "page_size": 2},
        headers={"Authorization": "key mock-key", "Accept": "application/json"},
        timeout=3,
        allow_redirects=False,
    )


@pytest.mark.parametrize(
    "count, next_page, number, ids",
    [
        (2, None, "3001", ["bl123"]),
        (1, "more", "3001", ["bl123"]),
        (1, None, "3001", ["other"]),
        (1, None, "unknown", ["bl123"]),
    ],
)
def test_unresolved_bricklink_lookup(
    client, part_records, bricklink_lookup, count, next_page, number, ids
):
    bricklink_lookup.return_value.json.return_value = {
        "count": count,
        "next": next_page,
        "results": [{"part_num": number, "external_ids": {"BrickLink": ids}}],
    }
    response = client.get("/api/v1/parts/bl123", headers=HEADERS)
    assert response.status_code == 404
    assert response.json == {"error": "Part not found"}


@pytest.mark.parametrize("status", [401, 403, 429, 500, 200, None])
def test_bricklink_unavailable(client, bricklink_lookup, status):
    import requests

    if status is None:
        bricklink_lookup.side_effect = requests.Timeout()
    bricklink_lookup.return_value.status_code = status
    bricklink_lookup.return_value.json.side_effect = ValueError()
    response = client.get("/api/v1/parts/bl123", headers=HEADERS)
    assert response.status_code == 503
    assert response.json == {"error": "Part lookup unavailable"}
    assert bricklink_lookup.call_count == 1


def test_category_shelves_rank_distinct_other_parts(client, part_records):
    url = "/api/v1/parts/3001"
    assert client.get(url, headers=HEADERS).json["category_shelves"] == []
    category = part_records["part"].part_cat_id
    other = RebrickablePartCategories(name="Other")
    db.session.add(other)
    db.session.flush()
    for num in ("a", "b", "c"):
        db.session.add(
            RebrickableParts(
                part_num=num, name=num, part_cat_id=other.id if num == "c" else category
            )
        )
    db.session.flush()
    for num, shelf, qty in [
        ("a", "4", None),
        ("a", "4", 2),
        ("b", "4 ", 1),
        ("c", "4", 1),
        ("a", "1", 1),
        ("a", "2", 1),
        ("a", "3", 1),
        ("b", "1", 0),
        ("b", " ", 1),
    ]:
        db.session.add(
            PartStorage(part_num=num, location=shelf, level="2", quantity=qty)
        )
    db.session.commit()
    assert client.get(url, headers=HEADERS).json["category_shelves"] == [
        {"location": "4", "level": "2", "part_count": 2},
        {"location": "1", "level": "2", "part_count": 1},
        {"location": "2", "level": "2", "part_count": 1},
    ]


def test_related_boxes_include_siblings_and_alternates_only(client, part_records):
    root, old, newer, alt, printed = "57910", "62712", "92013", "67696", "3001"
    for number in (root, old, newer, alt):
        db.session.add(
            RebrickableParts(
                part_num=number,
                name=number,
                part_cat_id=part_records["part"].part_cat_id,
            )
        )
    db.session.flush()
    for kind, child in (("M", old), ("M", newer), ("A", alt), ("P", printed)):
        db.session.add(
            RebrickablePartRelationships(
                rel_type=kind, parent_part_num=root, child_part_num=child
            )
        )
    db.session.add(PartStorage(part_num=newer, location="8", level="3", box="51"))
    db.session.commit()
    family = client.get(f"/api/v1/parts/{old}", headers=HEADERS).json["storage_family"]
    assert {row["part_num"] for row in family} == {root, old, newer, alt}
    assert [row["part_num"] for row in family if row["stored"]] == [newer]
    assert [row["part_num"] for row in family if row["root"]] == [root]


def test_register_separate_variant_is_atomic(client, part_records):
    url = "/api/v1/parts/3001pb016/storage/assignment"
    payload = dict(
        register_variant_name="Example variant",
        location="4",
        level="8",
        box="5",
        require_free=True,
    )
    db.session.add(PartStorage(part_num="3001", location="4", level="8", box="5"))
    db.session.commit()
    assert client.put(url, headers=HEADERS, json=payload).status_code == 409
    assert db.session.get(RebrickableParts, "3001pb016") is None
    payload["box"] = "6"
    for _ in range(2):
        assert client.put(url, headers=HEADERS, json=payload).status_code == 200
    assert db.session.get(RebrickableParts, "3001pb016").name == "Example variant"
    assert PartStorage.query.filter_by(part_num="3001pb016").one().box == "6"
