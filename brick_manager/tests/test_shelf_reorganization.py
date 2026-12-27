import pytest
from models import PartStorage, RebrickablePartCategories, RebrickableParts, db
from services import label_queue_service as labels
from sqlalchemy.exc import SQLAlchemyError

BASE = "/api/v1/set-locations/part-boxes/shelf/"
HEADERS = {"Authorization": "Bearer test-shelf"}
ADDRESS = dict(location="2", level="4")
BODY = dict(
    **ADDRESS,
    boxes=[dict(box="10", part_num="2744"), dict(box="7", part_num="32531")],
    queue_labels=True,
)


@pytest.fixture()
def shelf(app, client, monkeypatch):
    monkeypatch.setitem(app.config, "BRICK_MANAGER_SET_LOCATION_API_KEY", "test-shelf")
    db.session.add(RebrickablePartCategories(id=1, name="Bricks"))
    for part in ["2744", "32531", "30179"]:
        db.session.add(RebrickableParts(part_num=part, name=part, part_cat_id=1))
    db.session.add_all(
        [
            PartStorage(**ADDRESS, box="20", part_num="2744", quantity=5, notes="keep"),
            PartStorage(**ADDRESS, box="1", part_num="30179", quantity=2),
            PartStorage(location="2", level="3", box="1", part_num="30179"),
        ]
    )
    db.session.commit()
    return lambda action, body: client.post(BASE + action, headers=HEADERS, json=body)


def test_replace(shelf, client):
    assert client.post(BASE + "preview", json=BODY).status_code == 401
    assert (
        shelf("labels", dict(**ADDRESS, boxes=["1"], confirmed=True)).status_code == 200
    )
    plan = shelf("preview", BODY).json
    assert plan["removed_marks"][0]["box"] == "1"
    assert PartStorage.query.filter_by(box="20").count() == 1
    approval = dict(plan_id=plan["plan_id"], confirmed=True)
    assert shelf("apply", dict(approval, confirmed=1)).status_code == 400
    for _ in range(2):
        assert shelf("apply", approval).json["queued"] == 2
    moved = PartStorage.query.filter_by(box="10").one()
    assert (moved.quantity, moved.notes) == (5, "keep")
    assert (
        PartStorage.query.filter_by(box=None, location=None, level=None).one().quantity
        == 2
    )
    assert PartStorage.query.filter_by(box="7").one().quantity is None
    assert PartStorage.query.filter_by(level="3").one().box == "1"
    assert sorted((m["target"]["box"], m["label_format"]) for m in labels.marks()) == [
        ("10", "avery_3657"),
        ("7", "avery_3657"),
    ]


@pytest.mark.parametrize(
    "boxes",
    [
        [],
        [BODY["boxes"][0]] * 2,
        [dict(box="?", part_num="2744")],
        [dict(box="5", part_num="unknown")],
        [dict(box="5", part_num=[])],
        [dict(box="5", part_num=["2744", None])],
        [dict(box="5", part_num=["2744", "unknown"])],
        [dict(box="5", part_num=["2744", "2744"])],
        [dict(box="5", part_num=["2744", "32531"]), BODY["boxes"][0]],
        [dict(box="10", part_num="32531"), BODY["boxes"][0]],
    ],
)
def test_invalid(shelf, boxes):
    assert shelf("preview", dict(BODY, boxes=boxes)).status_code == 400


def test_stale(shelf):
    plan = shelf("preview", BODY).json
    PartStorage.query.filter_by(box="20").one().quantity = 6
    db.session.commit()
    assert (
        shelf("apply", dict(plan_id=plan["plan_id"], confirmed=True)).status_code == 409
    )
    assert not labels.marks()


def test_shared_box_preserves_rows_and_queues_once(shelf, client):
    parts = ["2744", "30179", "32531"]
    plan = shelf("preview", dict(BODY, boxes=[dict(box="3", part_num=parts)])).json
    assert {c["part_num"]: c["after"] for c in plan["changes"]} == dict.fromkeys(
        parts, "3"
    )
    for _ in range(2):
        assert (
            shelf("apply", dict(plan_id=plan["plan_id"], confirmed=True)).json["queued"]
            == 1
        )
    rows = PartStorage.query.filter_by(**ADDRESS, box="3").all()
    assert {r.part_num: r.quantity for r in rows} == {
        "2744": 5,
        "30179": 2,
        "32531": None,
    }
    marks = labels.marks()
    assert len(marks) == 1
    assert {i["part_num"] for i in labels._info(marks[0]["target"])["items"]} == set(
        parts
    )
    result = client.post(
        "/warehouse/label-marks/sheet",
        json=dict(marks=marks, label_format="avery_3657"),
    )
    assert result.data.startswith(b"%PDF")


def test_rollback(shelf, monkeypatch):
    plan = shelf("preview", BODY).json

    def fail(target, label_format):
        db.session.flush()
        raise SQLAlchemyError()

    monkeypatch.setattr(labels, "stage_label", fail)
    assert (
        shelf("apply", dict(plan_id=plan["plan_id"], confirmed=True)).status_code == 503
    )
    assert PartStorage.query.filter_by(box="20").count() == 1
    assert PartStorage.query.count() == 3


def test_labels(shelf):
    assert (
        shelf("labels", dict(**ADDRESS, boxes=["1", "9"], confirmed=True)).status_code
        == 404
    )
    assert not labels.marks()
    for _ in range(2):
        assert (
            shelf("labels", dict(**ADDRESS, boxes=["1"], confirmed=True)).json["queued"]
            == 1
        )
    assert len(labels.marks()) == 1


def photo_item(box, part, condition="good", size="small"):
    return dict(
        box=box,
        part_num=part,
        label_box=box,
        label_part=part,
        condition=condition,
        size=size,
    )


def photo(shelf, items, **kwargs):
    body = dict(**ADDRESS, complete=True, renumber=False, observations=items)
    body.update(kwargs)
    return shelf("photo", body)


def test_photo_mixed_labels_and_missing_box(shelf, client):
    items = [
        photo_item("2", "2744", "handwritten"),
        photo_item("3", "32531", "damaged", "large"),
    ]
    plan = photo(shelf, items).json
    assert [r["part_num"] for r in plan["changes"] if r["after"] is None] == ["30179"]
    assert not labels.marks()
    approval = dict(plan_id=plan["plan_id"], confirmed=True)
    for _ in range(2):
        assert shelf("apply", approval).json["queued"] == 2
    marks = labels.marks()
    assert {m["target"]["box"]: m["label_format"] for m in marks} == {
        "2": "avery_3657",
        "3": "avery_3474",
    }
    assert (
        client.post(
            "/warehouse/label-marks/sheet",
            json=dict(marks=marks, label_format="avery_3657"),
        ).status_code
        == 409
    )
    for m in marks:
        result = client.post(
            "/warehouse/label-marks/sheet",
            json=dict(marks=[m], label_format=m["label_format"]),
        )
        assert result.data.startswith(b"%PDF")
    assert len(labels.marks()) == 2
    assert PartStorage.query.filter_by(location=None).one().quantity == 2


def test_photo_correct_and_incorrect(shelf):
    items = [
        photo_item("1", "30179"),
        dict(photo_item("20", "2744"), label_part="30179"),
    ]
    p = photo(shelf, items).json
    assert p["reprints"] == [
        dict(box="20", label_format="avery_3657", reasons=["part_number"])
    ]
    assert (
        shelf("apply", dict(plan_id=p["plan_id"], confirmed=True)).json["queued"] == 1
    )
    assert labels.marks()[0]["target"]["box"] == "20"


def test_shared_photo_counts_boxes_and_compares_sets(shelf):
    parts = ["30179", "32531"]
    item = dict(photo_item("1", parts), label_part=parts[::-1])
    items = [item, photo_item("20", "2744")]
    plan = photo(shelf, items, renumber=True).json
    assert plan["check_contents"] == [dict(box="1", stored=["30179"], observed=parts)]
    assert [r["box"] for r in plan["reprints"]] == ["2"]
    assert (
        shelf("apply", dict(plan_id=plan["plan_id"], confirmed=True)).json["queued"]
        == 1
    )
    again = photo(shelf, [dict(item, label_part="30179"), photo_item("2", "2744")]).json
    assert again["check_contents"] == []
    assert again["reprints"] == [
        dict(box="1", label_format="avery_3657", reasons=["part_number"])
    ]


@pytest.mark.parametrize(
    "changes,complete",
    [
        ({}, False),
        ({"part_num": None}, True),
        ({"condition": "unknown"}, True),
        ({"condition": "missing", "size": "unknown"}, True),
    ],
)
def test_incomplete_photo_has_no_plan(shelf, changes, complete):
    p = photo(
        shelf, [dict(photo_item("1", "30179"), **changes)], complete=complete
    ).json
    assert p["plan_id"] is None and p["issues"] and not p["changes"]
    assert len(p["current"]) == 2 and not labels.marks()


def test_photo_order_and_stale(shelf):
    items = [photo_item("20", "2744"), photo_item("1", "30179")]
    plan = photo(shelf, items, renumber=True).json
    assert [r["box"] for r in plan["reprints"]] == ["1", "2"]
    assert plan["boxes"][0] == dict(box="1", part_num="2744")
    assert plan["check_contents"] == [dict(box="1", stored=["30179"], observed="2744")]
    PartStorage.query.filter_by(box="20").one().quantity = 6
    db.session.commit()
    assert (
        shelf("apply", dict(plan_id=plan["plan_id"], confirmed=True)).status_code == 409
    )
    assert not labels.marks()
    assert photo(shelf, items, complete="false").status_code == 400
    assert photo(shelf, [photo_item("1", "30179", size="bad")]).status_code == 400


def test_expired_photo_cannot_change_inventory(shelf):
    from models import SetLocationPlan

    plan = photo(shelf, [photo_item("1", "30179", "missing")]).json
    db.session.get(SetLocationPlan, plan["plan_id"]).created_at = 1
    db.session.commit()
    assert (
        shelf("apply", dict(plan_id=plan["plan_id"], confirmed=True)).status_code == 409
    )
    assert PartStorage.query.filter_by(**ADDRESS).count() == 2
    assert not labels.marks()


def test_photo_rollback_after_first_mark(shelf, monkeypatch):
    plan = photo(
        shelf,
        [
            photo_item("2", "2744", "missing"),
            photo_item("3", "32531", "illegible", "large"),
        ],
    ).json
    stage = labels.stage_label

    def fail_second(target, label_format):
        if target["box"] == "3":
            db.session.flush()
            raise SQLAlchemyError()
        stage(target, label_format)

    monkeypatch.setattr(labels, "stage_label", fail_second)
    assert (
        shelf("apply", dict(plan_id=plan["plan_id"], confirmed=True)).status_code == 503
    )
    assert {row.box for row in PartStorage.query.filter_by(**ADDRESS)} == {"1", "20"}
    assert not labels.marks()


def test_photo_requires_authorization_and_unique_boxes(client, shelf):
    item = photo_item("1", "30179")
    assert client.post(BASE + "photo", json={}).status_code == 401
    result = photo(shelf, [item, item]).json
    assert result["issues"] and result["plan_id"] is None
    assert not labels.marks()
