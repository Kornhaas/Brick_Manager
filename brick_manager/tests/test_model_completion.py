"""Build readiness excludes spare quantities in both inventory models."""

import pytest
from models import User_Parts, User_Set, UserMinifigurePart, db
from services.collection_summary_service import set_quantity_totals
from services.dashboard_service import build_dashboard_data

from brick_manager.tests.test_set_detail import DetailMarkup, seed_set_copies


@pytest.fixture
def buildable():
    first, second = seed_set_copies()
    db.session.get(User_Parts, first.regular).have_quantity = 5
    db.session.get(User_Parts, first.spare).have_quantity = 0
    figure = db.session.get(UserMinifigurePart, first.minifig)
    figure.have_quantity = 2
    spare = UserMinifigurePart(
        part_num=figure.part_num,
        color_id=figure.color_id,
        user_set_id=first.id,
        minifigure_id=figure.minifigure_id,
        quantity=2,
        have_quantity=0,
        is_spare=True,
    )
    db.session.add(spare)
    db.session.commit()
    return first, second, spare.id


def test_buildable_set_has_full_model_progress_and_separate_spares(client, buildable):
    first, _, _ = buildable
    totals = set_quantity_totals([first.id])[first.id]
    assert totals == {"required": 7, "owned": 7, "spare_required": 3, "spare_owned": 0}
    data = client.get(f"/set_maintain/{first.id}").get_json()
    assert data["completeness_percentage"] == 100
    assert data["spare_completeness_percentage"] == 0
    page = client.get(f"/set_maintain?box_id={first.id}").text
    assert "7/7" in page
    assert "Modellteile" in page
    assert "Ersatzteile: 0.0 %" in page


@pytest.mark.parametrize(
    "completion,expected", [("complete", [1]), ("incomplete", []), ("no-parts", [])]
)
def test_completion_filters_use_model_parts(client, buildable, completion, expected):
    response = client.get(
        "/set_maintain", query_string={"box_id": "1", "completion": completion}
    )
    assert DetailMarkup(response).rows == expected


def test_spare_edits_do_not_change_model_percentage(client, buildable):
    first, _, spare_id = buildable
    saved = client.post(first.path, json={f"minifig_part_id_{spare_id}": 1})
    assert saved.status_code == 200
    assert saved.json["completeness_percentage"] == 100
    assert saved.json["spare_completeness_percentage"] == 33.33
    saved = client.post(first.path, json={f"part_id_{first.regular}": 4})
    assert saved.json["completeness_percentage"] == 85.71
    assert saved.json["spare_completeness_percentage"] == 33.33


def test_missing_rows_and_summary_identify_model_and_spare_parts(client, buildable):
    first, _, _ = buildable
    page = client.get(f"/missing_parts?box_id={first.id}").text
    assert 'data-part-role="spare"' in page
    assert "Nur Ersatzteile fehlen" in page
    db.session.get(User_Parts, first.regular).have_quantity = 4
    db.session.commit()
    page = client.get(f"/missing_parts?box_id={first.id}").text
    assert 'data-part-role="model"' in page
    assert "Modellteil" in page


def test_dashboard_completion_and_counts_exclude_spares_only_for_build_readiness(
    client, buildable
):
    data = build_dashboard_data()
    assert data["model_required_parts"] == 14
    assert data["model_owned_parts"] == 11
    assert data["complete_sets"] == 1
    assert data["incomplete_sets"] == 1
    assert data["required_parts"] == 18  # Physical totals still include every spare.


def test_sealed_guarantee_and_empty_spare_inventory(client, buildable):
    first, second, _ = buildable
    db.session.get(User_Set, first.id).status = "sealed"
    User_Parts.query.filter_by(user_set_id=second.id, is_spare=True).delete()
    db.session.commit()
    sealed = client.get(f"/set_maintain/{first.id}").json
    assert (
        sealed["completeness_percentage"]
        == sealed["spare_completeness_percentage"]
        == 100
    )
    assert (
        client.get(f"/set_maintain/{second.id}").json["spare_completeness_percentage"]
        is None
    )


def test_missing_view_can_show_only_spares_of_a_buildable_set(client, buildable):
    response = client.get(
        "/missing_parts?box_id=1&completion=complete&include_spare=true"
    )
    assert response.text.count('data-part-role="spare"') == 2
    assert 'data-part-role="model"' not in response.text
    assert (
        'class="missing-row"'
        not in client.get("/missing_parts?box_id=1&include_spare=false").text
    )


def test_spares_alone_never_imply_build_readiness(client, buildable):
    first, _, _ = buildable
    User_Parts.query.filter_by(user_set_id=first.id, is_spare=False).delete()
    UserMinifigurePart.query.filter_by(user_set_id=first.id, is_spare=False).delete()
    db.session.get(User_Parts, first.spare).have_quantity = 1
    db.session.commit()
    data = client.get(f"/set_maintain/{first.id}").json
    assert data["completeness_percentage"] == 0
    assert data["spare_completeness_percentage"] == 33.33
    response = client.get("/set_maintain?box_id=1&completion=complete")
    assert DetailMarkup(response).rows == []
    response = client.get("/set_maintain?box_id=1&completion=no-parts")
    assert DetailMarkup(response).rows == [first.id]
