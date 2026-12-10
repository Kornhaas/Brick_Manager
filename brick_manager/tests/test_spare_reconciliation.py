"""Reassign counted spares without changing physical totals or other copies."""

import pytest
from models import (
    RebrickableColors,
    User_Parts,
    User_Set,
    UserMinifigurePart,
    db,
)
from services import spare_reconciliation_service as service
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm.exc import StaleDataError
from werkzeug.datastructures import MultiDict

from brick_manager.tests.test_set_detail import seed_set_copies


@pytest.fixture
def counted(app):
    first, second = seed_set_copies()
    main = db.session.get(User_Parts, first.regular)
    main.quantity, main.have_quantity = 4, 3
    spare = db.session.get(User_Parts, first.spare)
    spare.part_num = main.part_num
    db.session.commit()
    return first, second


def quantities(copy):
    return (
        db.session.get(User_Parts, copy.regular).have_quantity,
        db.session.get(User_Parts, copy.spare).have_quantity,
    )


def test_example_conserves_total_and_is_idempotent(counted):
    first, second = counted
    result = service.reconcile_spares([first.id])
    db.session.commit()
    assert quantities(first) == (4, 0)
    assert quantities(second) == (4, 1)
    assert result["transferred"] == 1
    assert result["updated_sets"] == 1
    assert result["updated_rows"] == 2
    assert service.reconcile_spares([first.id])["transferred"] == 0


@pytest.mark.parametrize(
    "main_owned,spare_owned,expected",
    [(1, 1, (2, 0)), (3, 3, (4, 2)), (4, 1, (4, 1)), (None, 1, (1, 0))],
)
def test_transfer_is_limited_by_need_and_available_count(
    counted, main_owned, spare_owned, expected
):
    first, _ = counted
    db.session.get(User_Parts, first.regular).have_quantity = main_owned
    db.session.get(User_Parts, first.spare).have_quantity = spare_owned
    db.session.commit()
    service.reconcile_spares([first.id])
    db.session.commit()
    assert quantities(first) == expected


def test_color_and_set_copy_boundaries(counted):
    first, second = counted
    db.session.add(RebrickableColors(id=99, name="Other", rgb="000000"))
    db.session.get(User_Parts, first.spare).color_id = 99
    # A same-color spare in the second copy must not help the first one.
    db.session.get(User_Parts, second.spare).part_num = "3001"
    db.session.get(User_Parts, second.regular).have_quantity = 5
    db.session.commit()
    assert service.reconcile_spares([first.id, second.id])["transferred"] == 0
    assert quantities(first) == (3, 1)
    assert quantities(second) == (5, 1)


def test_minifigure_and_regular_rows_share_only_same_part_and_color(counted):
    first, _ = counted
    main = db.session.get(User_Parts, first.regular)
    main.have_quantity = 4
    figure = db.session.get(UserMinifigurePart, first.minifig)
    figure.part_num, figure.quantity, figure.have_quantity = main.part_num, 2, 0
    db.session.get(User_Parts, first.spare).have_quantity = 1
    figure_spare = UserMinifigurePart(
        part_num=main.part_num,
        color_id=main.color_id,
        quantity=2,
        have_quantity=2,
        user_set_id=first.id,
        minifigure_id=figure.minifigure_id,
        is_spare=True,
    )
    db.session.add(figure_spare)
    db.session.commit()
    result = service.reconcile_spares([first.id])
    db.session.commit()
    assert quantities(first) == (4, 0)
    assert figure.have_quantity == 2
    assert figure_spare.have_quantity == 1
    assert result["transferred"] == 2


def test_duplicate_main_rows_cannot_consume_spares_twice(counted):
    first, _ = counted
    db.session.add(
        User_Parts(
            part_num="3001",
            color_id=5,
            user_set_id=first.id,
            quantity=3,
            have_quantity=0,
            is_spare=False,
        )
    )
    db.session.get(User_Parts, first.spare).have_quantity = 2
    db.session.commit()
    result = service.reconcile_spares([first.id])
    db.session.commit()
    rows = User_Parts.query.filter_by(user_set_id=first.id, part_num="3001").all()
    assert sum(r.have_quantity for r in rows) == 5
    assert sum(r.have_quantity for r in rows if r.is_spare) == 0
    assert result["transferred"] == 2


def test_sealed_sets_and_metadata_are_preserved(counted):
    first, _ = counted
    copy = db.session.get(User_Set, first.id)
    copy.status, copy.label_printed, copy.storage_location = "sealed", True, "Turm 1"
    db.session.commit()
    assert service.reconcile_spares([first.id])["transferred"] == 0
    assert quantities(first) == (3, 1)
    assert (copy.status, copy.label_printed, copy.storage_location) == (
        "sealed",
        True,
        "Turm 1",
    )


def test_post_cleans_entire_filtered_selection_and_keeps_context(client, counted):
    first, second = counted
    response = client.post(
        "/set_maintain/reconcile_spares",
        data={
            "box_id": str(first.id),
            "q": "1000",
            "page": "1",
            "per_page": "25",
            "sort": "box_id",
        },
    )
    assert response.status_code == 302
    assert f"box_id={first.id}" in response.location
    assert "q=1000" in response.location
    assert quantities(first) == (4, 0)
    assert quantities(second) == (4, 1)
    page = client.get(response.location).text
    assert "1 gezähltes Ersatzteil" in page
    assert 'id="reconcile-spares"' in page


@pytest.mark.parametrize(
    "fields",
    [
        {"box_id": "invalid"},
        {"status": "invalid"},
        {"per_page": "0"},
        {"unexpected": "value"},
    ],
)
def test_invalid_scope_cannot_fall_back_to_whole_collection(client, counted, fields):
    assert client.post("/set_maintain/reconcile_spares", data=fields).status_code == 400
    assert quantities(counted[0]) == (3, 1)


def test_get_cannot_mutate_and_csrf_is_required(client, app, counted, monkeypatch):
    assert client.get("/set_maintain/reconcile_spares").status_code == 405
    monkeypatch.setitem(app.config, "WTF_CSRF_ENABLED", True)
    assert client.post("/set_maintain/reconcile_spares").status_code == 403
    assert (
        client.post(
            "/set_maintain/reconcile_spares", data={"csrf_token": "ungültig"}
        ).status_code
        == 403
    )
    page = client.get("/set_maintain").text
    with client.session_transaction() as state:
        token = state["set_cleanup_csrf"]
    assert token in page
    assert (
        client.post(
            "/set_maintain/reconcile_spares",
            data={"csrf_token": token, "box_id": str(counted[0].id)},
        ).status_code
        == 302
    )
    assert quantities(counted[0]) == (4, 0)


def test_commit_failure_rolls_back_every_transfer(client, counted, monkeypatch):
    def fail():
        raise SQLAlchemyError("private database details")

    monkeypatch.setattr(db.session, "commit", fail)
    response = client.post("/set_maintain/reconcile_spares")
    assert response.status_code == 409
    assert "private database" not in response.text
    assert quantities(counted[0]) == (3, 1)


def test_stale_source_rolls_back_an_already_updated_target(counted):
    first, _ = counted
    rows = [
        {
            "kind": "regular",
            "id": row.id,
            "user_set_id": row.user_set_id,
            "part_num": row.part_num,
            "color_id": row.color_id,
            "quantity": row.quantity,
            "have_quantity": row.have_quantity,
            "is_spare": row.is_spare,
        }
        for row in User_Parts.query.filter_by(user_set_id=first.id).all()
    ]
    plan = service.plan_transfers(rows)
    db.session.get(User_Parts, first.spare).have_quantity = 0
    db.session.commit()
    with pytest.raises(StaleDataError):
        service.apply_transfers(plan["changes"])
    db.session.rollback()
    assert quantities(first) == (3, 0)


def test_post_covers_more_than_first_results_page(client, counted):
    for identifier in range(3, 29):
        db.session.add(User_Set(id=identifier, set_num="1000-1", status="unknown"))
        db.session.add_all(
            [
                User_Parts(
                    user_set_id=identifier,
                    part_num="3001",
                    color_id=5,
                    quantity=4,
                    have_quantity=3,
                    is_spare=False,
                ),
                User_Parts(
                    user_set_id=identifier,
                    part_num="3001",
                    color_id=5,
                    quantity=1,
                    have_quantity=1,
                    is_spare=True,
                ),
            ]
        )
    db.session.commit()
    result = client.post(
        "/set_maintain/reconcile_spares", data={"per_page": "25", "page": "1"}
    )
    assert result.status_code == 302
    assert "27 gezählte Ersatzteile" in client.get(result.location).text
    last = User_Parts.query.filter_by(user_set_id=28, is_spare=False).one()
    assert last.have_quantity == 4


def test_duplicate_filter_cannot_change_selection(client, counted):
    fields = MultiDict([("box_id", str(counted[0].id)), ("box_id", str(counted[1].id))])
    assert client.post("/set_maintain/reconcile_spares", data=fields).status_code == 400
    assert quantities(counted[0]) == (3, 1)
