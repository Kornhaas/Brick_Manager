"""Exercise the API against an isolated collection with two identical sets."""

import pytest
from models import User_Set, db
from sqlalchemy import select

from brick_manager.tests.test_set_detail import inventory, seed_set_copies

URL = "/api/v1/set-locations"
KEY = "test-location-only"
HEADERS = {"Authorization": f"Bearer {KEY}"}
FIRST = "Turm 02 / Position 01 von unten"
SECOND = "Turm 02 / Position 02 von unten"


@pytest.fixture(autouse=True)
def enable_location_api(app, monkeypatch):
    monkeypatch.setitem(app.config, "BRICK_MANAGER_SET_LOCATION_API_KEY", KEY)


@pytest.fixture
def copies():
    copies = seed_set_copies()
    for copy, location in zip(copies, (FIRST, SECOND), strict=True):
        db.session.get(User_Set, copy.id).storage_location = location
    db.session.commit()
    return copies


def saved_locations():
    return db.session.scalars(
        select(User_Set.storage_location).order_by(User_Set.id)
    ).all()


def at(box_id, position, tower=2):
    return {"box_id": box_id, "position": position, "tower": tower}


def preview(client, changes):
    return client.post(URL + "/preview", headers=HEADERS, json={"changes": changes})


def apply(client, plan_id, confirmed=True):
    return client.post(
        URL + "/apply",
        headers=HEADERS,
        json={"plan_id": plan_id, "confirmed": confirmed},
    )


def test_independent_credentials_and_disabled_default(client, app, monkeypatch):
    general = app.config["BRICK_MANAGER_CLIENT_API_KEY"]
    for method, suffix in (("GET", ""), ("POST", "/preview"), ("POST", "/apply")):
        for headers in ({}, {"Authorization": f"Bearer {general}"}):
            assert (
                client.open(URL + suffix, method=method, headers=headers).status_code
                == 401
            )
    assert client.get("/api/v1/parts/3001", headers=HEADERS).status_code == 401
    for invalid in ("", general):
        monkeypatch.setitem(app.config, "BRICK_MANAGER_SET_LOCATION_API_KEY", invalid)
        assert client.get(URL, headers=HEADERS).status_code == 503
    assert (
        client.get(
            "/api/v1/parts/3001", headers={"Authorization": f"Bearer {general}"}
        ).status_code
        == 503
    )


def test_same_set_copies_filter_and_page_independently(client, copies):
    for offset, copy in enumerate(copies):
        response = client.get(
            URL,
            query_string={
                "set_num": "1000-1",
                "tower": 2,
                "limit": 1,
                "offset": offset,
            },
            headers=HEADERS,
        )
        assert response.status_code == 200 and response.json["total"] == 2
        assert response.json["next_offset"] == (1 if offset == 0 else None)
        (row,) = response.json["items"]
        assert (row["box_id"], row["tower"], row["position"]) == (
            copy.id,
            2,
            offset + 1,
        )
    assert client.get(URL + "?box_id=99", headers=HEADERS).json["items"] == []


@pytest.mark.parametrize(
    "query",
    [
        "?box_id=1&box_id=2",
        "?box=2",
        "?offset=-1",
        "?box_id=foo",
        "?limit=0",
        "?limit=501",
        "?box_id=9999999999999999999",
    ],
)
def test_malformed_filter_fails_instead_of_broadening_selection(client, query):
    assert client.get(URL + query, headers=HEADERS).status_code == 400


def test_preview_explicit_confirmation_and_retry_of_a_swap(client, copies):
    before_inventory = [inventory(copy) for copy in copies]
    plan = preview(client, [at(1, 2), at(2, 1)])
    assert plan.status_code == 200 and plan.json["count"] == 2
    assert [(row["before"], row["after"]) for row in plan.json["changes"]] == [
        (FIRST, SECOND),
        (SECOND, FIRST),
    ]
    plan_id = plan.json["plan_id"]
    for invalid in (False, 1, "true", None):
        assert apply(client, plan_id, invalid).status_code == 400
    assert saved_locations() == [FIRST, SECOND]
    applied = apply(client, plan_id)
    assert applied.status_code == 200 and applied.json["already_applied"] is False
    assert saved_locations() == [SECOND, FIRST]
    assert [inventory(copy) for copy in copies] == before_inventory
    retry = apply(client, plan_id)
    assert retry.status_code == 200 and retry.json["already_applied"] is True
    assert retry.json["applied_at"] == applied.json["applied_at"]


def test_stale_plan_changes_no_other_box(client, copies):
    plan = preview(client, [at(1, 2), at(2, 1)]).json
    # A user moves one copy via the existing detail form after seeing the plan.
    response = client.post(
        copies[1].path, json={"storage_tower": "3", "storage_position": "4"}
    )
    assert response.status_code == 200
    assert apply(client, plan["plan_id"]).status_code == 409
    assert saved_locations() == [FIRST, "Turm 03 / Position 04 von unten"]


def test_target_claimed_after_preview_stays_with_its_current_box(client, copies):
    plan = preview(client, [at(1, 3)]).json
    response = client.post(
        copies[1].path, json={"storage_tower": "2", "storage_position": "3"}
    )
    assert response.status_code == 200
    assert apply(client, plan["plan_id"]).status_code == 409
    assert saved_locations() == [FIRST, "Turm 02 / Position 03 von unten"]


def test_conflicting_targets_and_unknown_box_do_not_issue_a_plan(client, copies):
    for changes in (
        [at(1, 2)],
        [at(1, 3), at(2, 3)],
        [at(1, 3), at(1, 4)],
        [at(999, 1)],
    ):
        result = preview(client, changes)
        assert result.status_code in {400, 404, 409}
        assert "error" in result.json and "plan_id" not in result.json
    assert saved_locations() == [FIRST, SECOND]


@pytest.mark.parametrize(
    "raw",
    [
        "{}",
        '{"plan_id":"a","confirmed":false,"confirmed":true}',
        '{"plan_id":"a","confirmed":true,"changes":[]}',
        "null",
        "[",
    ],
)
def test_malformed_confirmation_returns_json(client, raw):
    response = client.post(
        URL + "/apply", data=raw, content_type="application/json", headers=HEADERS
    )
    assert response.status_code == 400 and response.json["code"] == "invalid_request"
