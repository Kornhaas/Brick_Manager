"""Box filters must constrain every missing-parts view, including minifigures."""

import re

import pytest
from models import (
    RebrickableColors,
    RebrickableMinifigs,
    RebrickablePartCategories,
    RebrickableParts,
    RebrickableSets,
    RebrickableThemes,
    User_Minifigures,
    User_Parts,
    User_Set,
    UserMinifigurePart,
    db,
)


@pytest.fixture
def missing_boxes():
    seed_missing_boxes()


def seed_missing_boxes():
    """Synthetic boxes shared with the browser regression; no remote images."""
    db.session.add_all(
        [
            RebrickableThemes(id=1, name="Test theme"),
            RebrickablePartCategories(id=1, name="Bricks"),
            RebrickableColors(id=1, name="Red", rgb="C91A09", is_trans=False),
            RebrickableMinifigs(fig_num="fig-test", name="Test figure", num_parts=1),
        ]
    )
    db.session.flush()
    db.session.add(RebrickableParts(part_num="3001", name="Brick", part_cat_id=1))
    for box in (389, 390, 395, 401, 402, 3900):
        db.session.add(
            RebrickableSets(
                set_num=f"{box}-1",
                name=f"Box {box}",
                year=2024,
                theme_id=1,
                num_parts=5,
            )
        )
        db.session.flush()
        db.session.add(User_Set(id=box, set_num=f"{box}-1"))
        db.session.flush()
        figure = User_Minifigures(fig_num="fig-test", quantity=1, user_set_id=box)
        db.session.add(figure)
        db.session.flush()
        db.session.add_all(
            [
                User_Parts(
                    part_num="3001",
                    color_id=1,
                    quantity=2,
                    have_quantity=0,
                    user_set_id=box,
                    is_spare=False,
                ),
                User_Parts(
                    part_num="3001",
                    color_id=1,
                    quantity=1,
                    have_quantity=0,
                    user_set_id=box,
                    is_spare=True,
                ),
                UserMinifigurePart(
                    part_num="3001",
                    color_id=1,
                    quantity=2,
                    have_quantity=0,
                    user_set_id=box,
                    minifigure_id=figure.id,
                    is_spare=False,
                ),
            ]
        )
    db.session.commit()


@pytest.mark.parametrize(
    "path", ["/missing_parts_all", "/missing_parts_category/Bricks"]
)
@pytest.mark.parametrize(
    "expression,expected",
    [
        ("390-401", {390, 395, 401}),
        ("390–401", {390, 395, 401}),
        ("390−401", {390, 395, 401}),
        (" 0390 - 0401 ", {390, 395, 401}),
        ("0390", {390}),
        ("389;390-395,401", {389, 390, 395, 401}),
        ("999-1001", set()),
        ("", {389, 390, 395, 401, 402, 3900}),
    ],
)
def test_missing_parts_box_filter(client, missing_boxes, path, expression, expected):
    response = client.get(path, query_string={"set_filter": expression})
    assert response.status_code == 200
    items = response.get_json()
    assert {item["internal_id"] for item in items} == expected
    assert len(items) == len(expected) * 3
    assert sum(item["type"] == "Minifigure Part" for item in items) == len(expected)


def test_missing_parts_summary_matches_filtered_list(client, missing_boxes):
    response = client.get(
        "/missing_parts_categories?set_filter=390-401&include_spare=false"
    )
    result = response.get_json()
    assert response.status_code == 200
    assert result["statistics"]["has_filter"] is True
    assert result["statistics"]["filtered_sets_count"] == 3
    assert result["statistics"]["total_sets_checked"] == 6
    assert result["categories"] == [{"name": "Bricks", "count": 6, "total_missing": 12}]
    items = client.get(
        "/missing_parts_all?set_filter=390-401&include_spare=false"
    ).get_json()
    assert len(items) == 6
    assert not any(item["is_spare"] for item in items)
    assert sum(item["missing_quantity"] for item in items) == 12


@pytest.mark.parametrize(
    "path",
    [
        "/missing_parts",
        "/missing_parts_all",
        "/missing_parts_categories",
        "/missing_parts_category/Bricks",
    ],
)
@pytest.mark.parametrize(
    "expression", ["wrong", "401-390", "390-401;wrong", "0", "1-1000000000"]
)
def test_invalid_filter_never_returns_all_boxes(
    client, missing_boxes, path, expression
):
    response = client.get(path, query_string={"set_filter": expression})
    assert response.status_code == 400
    if path == "/missing_parts":
        html = re.sub(
            r"<script\b[^>]*>.*?</script>",
            "",
            response.get_data(as_text=True),
            flags=re.DOTALL,
        )
        assert "Boxnummernfilter ist ungültig" in html
        assert "Keine Fehlteile gefunden" not in html
    else:
        assert "Boxnummernfilter ist ungültig" in response.get_json()["error"]


def test_missing_parts_name_and_filter_are_consistent(client, missing_boxes):
    response = client.get("/missing_parts?set_filter=390-401")
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    heading = re.search(r"<h1>([^<]+)</h1>", html)[1]
    menu = re.search(r'href="/missing_parts">\s*<i[^>]*></i>\s*([^<]+)', html)[
        1
    ].strip()
    assert heading == menu
    assert f"<title>{heading}" in html
    assert 'name="set_filter"' in html
    assert 'value="390-401"' in html
