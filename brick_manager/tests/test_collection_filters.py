"""One filter language and presentation for set copies and missing inventory."""

import re
from html.parser import HTMLParser
from urllib.parse import parse_qs, urlsplit

import pytest
from models import (
    RebrickableColors,
    RebrickablePartCategories,
    RebrickableParts,
    RebrickableSets,
    RebrickableThemes,
    User_Parts,
    User_Set,
    db,
)

from brick_manager.tests.test_missing_parts_filter import seed_missing_boxes
from brick_manager.tests.test_set_detail import DetailMarkup


@pytest.fixture
def boxes():
    seed_missing_boxes()


class GroupingLinks(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.links = {}
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "a" and "data-missing-group" in attributes:
            self.links[attributes["data-missing-group"]] = attributes


@pytest.mark.parametrize("group", ["category", "color"])
def test_missing_group_switches_keep_filters_and_reset_page(client, boxes, group):
    filters = dict(
        box_id="389;390-401",
        q="Brick",
        theme="Test theme",
        status="unknown",
        completion="incomplete",
        label="not-printed",
        include_spare="false",
        per_page=25,
        page=2,
        group=group,
    )
    response = client.get("/missing_parts", query_string=filters)
    links = GroupingLinks(response.text).links
    assert set(links) == {"category", "color"}
    assert links[group]["aria-current"] == "true"
    alternate = "color" if group == "category" else "category"
    assert "aria-current" not in links[alternate]
    query = parse_qs(urlsplit(links[alternate]["href"]).query)
    assert query == {
        key: [str(value)]
        for key, value in {**filters, "group": alternate, "page": 1}.items()
    }
    regrouped = client.get(links[alternate]["href"])
    assert regrouped.status_code == 200
    assert regrouped.text.count('class="missing-row"') == 8
    assert GroupingLinks(regrouped.text).links[alternate]["aria-current"] == "true"


@pytest.mark.parametrize(
    "group,titles", [("category", {"Bricks", "Plates"}), ("color", {"Red", "Blue"})]
)
def test_missing_group_switch_organizes_the_same_positions(
    client, boxes, group, titles
):
    db.session.add_all(
        [
            RebrickableColors(id=2, name="Blue", rgb="0055BF", is_trans=False),
            RebrickablePartCategories(id=2, name="Plates"),
        ]
    )
    db.session.flush()
    db.session.add(RebrickableParts(part_num="3020", name="Plate", part_cat_id=2))
    db.session.flush()
    part = User_Parts.query.filter_by(user_set_id=389, is_spare=False).one()
    part.color_id, part.part_num = 2, "3020"
    db.session.commit()
    response = client.get(
        "/missing_parts",
        query_string={"box_id": "389;390", "group": group, "include_spare": "false"},
    )
    assert response.status_code == 200
    assert set(re.findall(r"<summary>(.*?) <span", response.text)) == titles
    assert response.text.count('class="missing-row"') == 4
    assert {int(box) for box in re.findall(r'data-box-id="(\d+)"', response.text)} == {
        389,
        390,
    }


@pytest.mark.parametrize(
    "expression,expected",
    [
        ("390-401", {390, 395, 401}),
        ("390–401;402", {390, 395, 401, 402}),
        ("390,401", {390, 401}),
        ("0390", {390}),
        ("999-1001", set()),
    ],
)
def test_set_maintenance_supports_box_selections(client, boxes, expression, expected):
    response = client.get("/set_maintain", query_string={"box_id": expression})
    assert response.status_code == 200
    assert {
        int(value) for value in re.findall(r'id="set-box-(\d+)"', response.text)
    } == expected


@pytest.mark.parametrize("path", ["/set_maintain", "/missing_parts"])
@pytest.mark.parametrize(
    "expression", ["wrong", "401-390", "390;wrong", "1-1000000000"]
)
def test_shared_filters_reject_invalid_box_selections(client, boxes, path, expression):
    response = client.get(path, query_string={"box_id": expression})
    assert response.status_code == 400
    assert "Boxnummernfilter ist ungültig" in response.text
    assert 'value="' + expression + '"' in response.text


@pytest.mark.parametrize("path", ["/set_maintain", "/missing_parts"])
def test_collection_pages_use_the_same_filter_controls(client, boxes, path):
    response = client.get(path, query_string={"box_id": "390;401"})
    assert response.status_code == 200
    assert "data-collection-filters=" in response.text
    for name in (
        "q",
        "box_id",
        "theme",
        "status",
        "completion",
        "label",
        "group",
        "per_page",
    ):
        assert f'name="{name}"' in response.text
    assert (
        'type="number" min="1" class="form-control" id="box-id-filter"'
        not in response.text
    )


def test_multiple_box_selection_survives_set_detail_navigation(client, boxes):
    detail = client.get(
        "/set_maintain/390/details",
        query_string={
            "return_to": "/set_maintain?box_id=390-401%3B402&group=theme&per_page=25"
        },
    )
    assert detail.status_code == 200
    query = parse_qs(urlsplit(DetailMarkup(detail).back_link).query)
    assert query["box_id"] == ["390-401;402"]
    assert query["group"] == ["theme"]
    assert query["per_page"] == ["25"]


@pytest.mark.parametrize("group", ["theme", "category", "color", "box"])
def test_missing_parts_are_grouped_without_losing_box_selection(client, boxes, group):
    response = client.get(
        "/missing_parts", query_string={"box_id": "390;401", "group": group}
    )
    assert response.status_code == 200
    assert 'class="missing-group"' in response.text
    assert {
        int(value) for value in re.findall(r'data-box-id="(\d+)"', response.text)
    } == {390, 401}
    assert len(re.findall(r'class="missing-row"', response.text)) == 6


def test_missing_filters_combine_theme_status_and_label(client, boxes):
    db.session.add(RebrickableThemes(id=2, name="Other theme"))
    db.session.get(RebrickableSets, "401-1").theme_id = 2
    selected = db.session.get(User_Set, 401)
    selected.status, selected.label_printed = "assembled", True
    db.session.commit()
    args = dict(
        box_id="390-402",
        theme="Other theme",
        status="assembled",
        label="printed",
        include_spare="false",
    )
    response = client.get("/missing_parts", query_string=args)
    assert response.status_code == 200
    assert {
        int(value) for value in re.findall(r'data-box-id="(\d+)"', response.text)
    } == {401}
    assert len(re.findall(r'class="missing-row"', response.text)) == 2


def test_missing_pagination_limits_positions_and_keeps_filters(client, boxes):
    db.session.add_all(
        [
            User_Parts(
                part_num="3001",
                color_id=1,
                quantity=2,
                have_quantity=0,
                user_set_id=390,
                is_spare=False,
            )
            for _ in range(30)
        ]
    )
    db.session.commit()
    first = client.get("/missing_parts?box_id=390&per_page=25&group=color")
    assert first.status_code == 200
    assert len(re.findall(r'class="missing-row"', first.text)) == 25
    assert 'id="missing-next"' in first.text
    second = client.get("/missing_parts?box_id=390&per_page=25&group=color&page=2")
    assert len(re.findall(r'class="missing-row"', second.text)) == 8
    assert 'value="390"' in second.text
    assert 'value="color" selected' in second.text
