"""Regression tests for sealed user sets."""

from unittest.mock import patch

import pytest
from models import (
    FULL_OWNERSHIP_STATUSES,
    NON_LOOSE_PART_STATUSES,
    RebrickablePartCategories,
    RebrickableSets,
    RebrickableThemes,
    User_Parts,
    User_Set,
    db,
)
from services.collection_summary_service import set_quantity_totals
from services.dashboard_service import build_dashboard_data
from services.rebrickable_sync_service import (
    get_local_missing_minifigure_parts,
    get_local_missing_parts,
)
from services.set_maintenance_service import inventory_details

from brick_manager.tests.test_missing_parts_filter import seed_missing_boxes
from brick_manager.tests.test_set_detail import DetailMarkup


@pytest.fixture
def sealed_box():
    """Reproduce an older sealed copy whose individual counts are still zero."""
    seed_missing_boxes()
    copy = db.session.get(User_Set, 389)
    copy.status = "sealed"
    db.session.commit()
    return copy


@pytest.mark.parametrize("include_spare", ["true", "false"])
def test_sealed_box_has_no_missing_positions(client, sealed_box, include_spare):
    response = client.get(
        "/missing_parts",
        query_string={"box_id": "389", "include_spare": include_spare},
    )
    assert response.status_code == 200
    assert 'class="missing-row"' not in response.text
    mixed = client.get("/missing_parts?box_id=389;390")
    assert 'data-box-id="389"' not in mixed.text
    assert mixed.text.count('class="missing-row"') == 3
    assert 'data-box-id="390"' in mixed.text


@pytest.mark.parametrize(
    "path", ["/missing_parts_all", "/missing_parts_category/Bricks"]
)
def test_sealed_box_is_excluded_from_missing_json(client, sealed_box, path):
    assert client.get(path + "?box_id=389").get_json() == []
    rows = client.get(path + "?box_id=389;390").get_json()
    assert {row["internal_id"] for row in rows} == {390}
    assert len(rows) == 3  # Regular, spare and minifigure quantities remain distinct.


def test_sealed_box_has_no_missing_categories(client, sealed_box):
    data = client.get("/missing_parts_categories?box_id=389").get_json()
    assert data["categories"] == []
    assert data["statistics"]["total_sets_checked"] == 6


@pytest.mark.parametrize(
    "completion,expected", [("complete", [389]), ("incomplete", []), ("no-parts", [])]
)
def test_sealed_box_uses_complete_inventory_filters(
    client, sealed_box, completion, expected
):
    response = client.get(
        "/set_maintain", query_string={"box_id": "389", "completion": completion}
    )
    assert response.status_code == 200
    assert DetailMarkup(response).rows == expected


def test_sealed_summary_and_progress_preserve_recorded_counts(client, sealed_box):
    assert set_quantity_totals([389])[389] == {
        "required": 4,
        "owned": 4,
        "spare_required": 1,
        "spare_owned": 1,
    }
    response = client.get("/set_maintain?box_id=389")
    assert "4/4" in response.text
    details = inventory_details(sealed_box)
    assert details["completeness_percentage"] == 100
    assert all(row["have_quantity"] == 0 for row in details["parts"])
    assert all(
        row["have_quantity"] == 0
        for figure in details["minifigs"]
        for row in figure["parts"]
    )
    # Status is a read-time guarantee; opening the views must not overwrite counts.
    db.session.expire_all()
    assert all(row.have_quantity == 0 for row in sealed_box.parts_in_set)
    assert all(row.have_quantity == 0 for row in sealed_box.user_minifigure_parts)


def test_sealed_detail_explains_recorded_quantities(client, sealed_box):
    response = client.get("/set_maintain/389/details")
    assert response.status_code == 200
    assert 'id="sealed-inventory-note"' in response.text
    assert "Einzeln erfasst" in response.text
    assert response.text.count('data-quantity-state="complete"') == 3
    assert 'data-quantity-state="missing"' not in response.text
    assert response.text.count("✓ Originalverpackt") == 3


def test_sealing_partial_counts_returns_full_progress_without_filling_counts(
    client, sealed_box
):
    other = db.session.get(User_Set, 390)
    other.parts_in_set[0].have_quantity = 1
    db.session.commit()
    response = client.post("/set_maintain/390/details", json={"status": "sealed"})
    assert response.status_code == 200
    assert response.get_json()["completeness_percentage"] == 100
    db.session.expire_all()
    assert sorted(row.have_quantity for row in other.parts_in_set) == [0, 1]
    assert set_quantity_totals([390])[390] == {
        "required": 4,
        "owned": 4,
        "spare_required": 1,
        "spare_owned": 1,
    }


@pytest.mark.parametrize("status", ["unknown", "complete", "assembled", "missingparts"])
def test_other_statuses_keep_counted_quantity_semantics(client, sealed_box, status):
    sealed_box.status = status
    db.session.commit()
    assert set_quantity_totals([389])[389] == {
        "required": 4,
        "owned": 0,
        "spare_required": 1,
        "spare_owned": 0,
    }
    assert inventory_details(sealed_box)["completeness_percentage"] == 0
    assert (
        client.get("/missing_parts?box_id=389").text.count('class="missing-row"') == 3
    )


@pytest.mark.parametrize("include_spare,expected", [(True, 15), (False, 10)])
def test_local_sync_missing_quantities_exclude_sealed(
    sealed_box, include_spare, expected
):
    rows = get_local_missing_parts(include_spare=include_spare)
    assert len(rows) == expected
    assert not any(row["set_num"] == "389-1" for row in rows)
    assert sum(row.get("is_minifig", False) for row in rows) == 5
    figures = get_local_missing_minifigure_parts(include_spare=include_spare)
    assert len(figures) == 5
    assert not any(row["set_num"] == "389-1" for row in figures)


def test_unsealing_restores_recorded_missing_inventory(client, sealed_box):
    response = client.post("/set_maintain/389/details", json={"status": "unknown"})
    assert response.status_code == 200
    assert response.get_json()["completeness_percentage"] == 0
    assert set_quantity_totals([389])[389] == {
        "required": 4,
        "owned": 0,
        "spare_required": 1,
        "spare_owned": 0,
    }
    assert (
        client.get("/missing_parts?box_id=389").text.count('class="missing-row"') == 3
    )


def test_sealed_dashboard_counts_inventory_as_owned(client, sealed_box):
    data = build_dashboard_data()
    assert data["owned_parts"] == 5
    assert data["required_parts"] == 30
    assert data["missing_parts"] == 25
    assert data["complete_sets"] == 1
    assert data["incomplete_sets"] == 5


def test_sealed_without_inventory_is_still_complete(client):
    copy_id = _create_user_set(status="sealed")
    response = client.get(f"/set_maintain?box_id={copy_id}&completion=complete")
    assert DetailMarkup(response).rows == [copy_id]
    assert (
        inventory_details(db.session.get(User_Set, copy_id))["completeness_percentage"]
        == 100
    )


def _create_user_set(status="unknown"):
    theme = RebrickableThemes(name="Test theme")
    db.session.add(theme)
    db.session.flush()
    template_set = RebrickableSets(
        set_num="10283-1",
        name="NASA Space Shuttle Discovery",
        year=2021,
        theme_id=theme.id,
        num_parts=2354,
    )
    db.session.add(template_set)
    db.session.flush()
    user_set = User_Set(set_num=template_set.set_num, status=status)
    db.session.add(user_set)
    db.session.commit()
    return user_set.id


def test_sealed_status_has_expected_inventory_semantics():
    assert "sealed" in FULL_OWNERSHIP_STATUSES
    assert "sealed" in NON_LOOSE_PART_STATUSES


def test_set_maintenance_renders_and_filters_sealed_status(client):
    _create_user_set(status="sealed")

    response = client.get("/set_maintain")

    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert '<option value="sealed">Originalverpackt</option>' in html
    assert "status-sealed" in html
    assert "Originalverpackt" in html


def test_existing_set_can_be_updated_to_sealed(client):
    user_set_id = _create_user_set()

    response = client.post(
        "/set_maintain/update",
        data={"user_set_id": user_set_id, "status": "sealed"},
    )

    assert response.status_code == 302
    assert db.session.get(User_Set, user_set_id).status == "sealed"


def test_set_search_result_offers_save_as_sealed(client):
    _create_user_set()

    response = client.post("/set_search", data={"set_number": "10283-1"})

    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "Originalverpackt hinzufügen" in html
    assert 'onclick="saveAsSealed(event)"' in html
    assert 'submitSet("sealed")' in html


def test_new_sealed_set_marks_inventory_as_owned(client):
    theme = RebrickableThemes(name="Test theme")
    category = RebrickablePartCategories(name="Brick")
    db.session.add_all([theme, category])
    db.session.flush()
    db.session.add(
        RebrickableSets(
            set_num="21318-1",
            name="Tree House",
            year=2019,
            theme_id=theme.id,
            num_parts=3036,
        )
    )
    db.session.commit()

    part = {
        "part_num": "3001",
        "name": "Brick 2 x 4",
        "category": category.id,
        "color": "Red",
        "color_rgb": "C91A09",
        "quantity": 4,
        "is_spare": False,
        "part_img_url": "https://example.test/3001.png",
    }
    with (
        patch("routes.set_search.fetch_set_parts_info", return_value=[part]),
        patch("routes.set_search.fetch_minifigs_info", return_value=[]),
    ):
        response = client.post(
            "/add_set",
            data={"set_number": "21318-1", "status": "sealed"},
        )

    assert response.status_code == 302
    user_set = User_Set.query.filter_by(set_num="21318-1").one()
    user_part = User_Parts.query.filter_by(user_set_id=user_set.id).one()
    assert user_set.status == "sealed"
    assert user_part.have_quantity == user_part.quantity == 4
