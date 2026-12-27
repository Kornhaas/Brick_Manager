"""Reconcile partial observations of physical boxes against a disposable collection."""

import pytest
from models import RebrickableSets, RebrickableThemes, SetLocationPlan, User_Set, db
from sqlalchemy import select

from brick_manager.tests.test_set_location_api import HEADERS, KEY, URL


@pytest.fixture
def tower(app, monkeypatch):
    monkeypatch.setitem(app.config, "BRICK_MANAGER_SET_LOCATION_API_KEY", KEY)
    theme = RebrickableThemes(name="Stunt")
    db.session.add(theme)
    db.session.flush()
    for number in ("60360-1", "60333-1", "1000-1"):
        db.session.add(
            RebrickableSets(
                set_num=number, name=number, theme_id=theme.id, year=2024, num_parts=1
            )
        )
    db.session.flush()
    shared = "Turm 28 / Position 04 von unten"
    for box, number, place in (
        (479, "60360-1", shared),
        (480, "60333-1", shared),
        (481, "60360-1", "Altes Fach"),
        (482, "1000-1", "Turm 28 / Position 01 von unten"),
    ):
        db.session.add(User_Set(id=box, set_num=number, storage_location=place))
    db.session.commit()


def audit(client, observations):
    response = client.post(
        URL + "/reconcile",
        headers=HEADERS,
        json={"tower": 28, "observations": observations},
    )
    assert response.status_code == 200
    return response.json


def test_tower_28_position_4_retains_both_boxes_and_creates_no_plan(client, tower):
    observations = [
        {"position": 4, "box_id": 479, "set_num": "60360-1"},
        {"position": 4, "set_num": "60333-1"},
    ]
    result = audit(client, observations)
    assert result["stored"] == [
        {"box_id": 482, "set_num": "1000-1", "position": 1},
        {"box_id": 479, "set_num": "60360-1", "position": 4},
        {"box_id": 480, "set_num": "60333-1", "position": 4},
    ]
    assert result["shared_positions"] == [{"position": 4, "box_ids": [479, 480]}]
    assert [(item["status"], item["box_ids"]) for item in result["observations"]] == [
        ("match", [479]),
        ("match", [480]),
    ]
    assert result["unobserved_box_ids"] == [482]
    assert result["changes"] == result["conflicts"] == []
    assert db.session.scalars(select(SetLocationPlan)).all() == []
    assert audit(client, [])["unobserved_box_ids"] == [482, 479, 480]


def test_unresolved_observations_cannot_generate_partial_preview_inputs(client, tower):
    response = audit(
        client,
        [
            {"position": 4, "set_num": "60360-1"},
            {"position": 6, "box_id": 480, "set_num": "1000-1"},
            {"position": 7, "box_id": 999},
            {"position": 8, "set_num": "absent"},
            {"position": 9},
            {"position": 10, "box_id": 482},
        ],
    )
    assert [(item["status"], item["box_ids"]) for item in response["observations"]] == [
        ("ambiguous", [479, 481]),
        ("set_mismatch", [480]),
        ("unknown_box", []),
        ("unknown_set", []),
        ("unreadable", []),
        ("move", [482]),
    ]
    assert response["changes"] == []


def test_conflicting_observations_and_new_arrival_at_shared_position(client, tower):
    duplicate = audit(
        client, [{"position": 4, "box_id": 480}, {"position": 5, "set_num": "60333-1"}]
    )
    assert [item["status"] for item in duplicate["observations"]] == [
        "duplicate_box",
        "duplicate_box",
    ]
    assert duplicate["changes"] == []
    arrival = audit(client, [{"position": 4, "box_id": 481}])
    assert arrival["conflicts"] == [
        {
            "code": "occupied_position",
            "tower": 28,
            "position": 4,
            "box_ids": [479, 480, 481],
        }
    ]
    assert arrival["changes"] == []


def test_moves_are_accepted_by_existing_preview_without_modifying_boxes(client, tower):
    before = db.session.execute(select(User_Set.id, User_Set.storage_location)).all()
    result = audit(
        client, [{"box_id": 482, "position": 3}, {"box_id": 481, "position": 1}]
    )
    assert result["changes"] == [
        {"box_id": 482, "set_num": "1000-1", "tower": 28, "position": 3},
        {"box_id": 481, "set_num": "60360-1", "tower": 28, "position": 1},
    ]
    assert result["observations"][1]["current_location"] == "Altes Fach"
    assert result["conflicts"] == []
    assert db.session.scalars(select(SetLocationPlan)).all() == []
    assert (
        client.post(
            URL + "/preview", headers=HEADERS, json={"changes": result["changes"]}
        ).status_code
        == 200
    )
    assert (
        db.session.execute(select(User_Set.id, User_Set.storage_location)).all()
        == before
    )


@pytest.mark.parametrize(
    "observations",
    [
        None,
        [{"position": 1}] * 501,
        [{"position": True}],
        [{"position": 0}],
        [{"position": 1, "box_id": None}],
        [{"position": 1, "set_num": ""}],
        [{"position": 1, "unexpected": True}],
        [{"set_num": "60333-1"}],
    ],
)
def test_reconciliation_rejects_malformed_observations(client, tower, observations):
    payload = {"tower": 28, "observations": observations}
    assert (
        client.post(URL + "/reconcile", headers=HEADERS, json=payload).status_code
        == 400
    )


def test_reconciliation_requires_dedicated_key_and_exact_payload(client, tower, app):
    payload = {"tower": 28, "observations": []}
    client_key = app.config["BRICK_MANAGER_CLIENT_API_KEY"]
    for headers in ({}, {"Authorization": f"Bearer {client_key}"}):
        assert (
            client.post(URL + "/reconcile", headers=headers, json=payload).status_code
            == 401
        )
    assert (
        client.post(
            URL + "/reconcile", headers=HEADERS, json={**payload, "tower": True}
        ).status_code
        == 400
    )
    assert (
        client.post(
            URL + "/reconcile?position=4", headers=HEADERS, json=payload
        ).status_code
        == 400
    )
