"""Filtered missing-inventory projection and stable grouping before pagination."""

from dataclasses import dataclass
from math import ceil
from typing import cast

from models import (
    RebrickableColors,
    RebrickableParts,
    RebrickableSets,
    RebrickableThemes,
    User_Parts,
    User_Set,
    UserMinifigurePart,
)
from sqlalchemy import or_
from sqlalchemy.orm import QueryableAttribute, joinedload

from services.collection_filter_service import filter_missing_set_query
from services.set_navigation_service import DEFAULT_FILTERS, list_parameters


def missing_filter_values(args):
    values = dict(args)
    values["box_id"] = args.get("box_id", args.get("set_filter", ""))
    filters = {**DEFAULT_FILTERS, **list_parameters(values)}
    group = args.get("group", "category")
    filters["group"] = (
        group if group in {"", "theme", "category", "color", "box"} else "category"
    )
    filters["include_spare"] = (
        "false" if args.get("include_spare", "true").lower() == "false" else "true"
    )
    return filters


@dataclass
class MissingInventoryPage:
    rows: list
    page: int
    per_page: int
    total: int
    missing_quantity: int
    boxes: int
    model_missing_quantity: int
    spare_missing_quantity: int

    @property
    def pages(self):
        return max(1, ceil(self.total / self.per_page))


def group_title(part, copy, group):
    catalog = part.rebrickable_part
    if group == "theme":
        theme = copy.template_set.theme
        return theme.name if theme else "Unbekanntes Thema"
    if group == "category":
        return (
            catalog.category.name
            if catalog and catalog.category
            else "Unbekannte Kategorie"
        )
    if group == "color":
        return (
            part.rebrickable_color.name
            if part.rebrickable_color
            else "Unbekannte Farbe"
        )
    if group == "box":
        return f"Box {copy.id} · {copy.template_set.name}"
    return "Alle Fehlteile"


def missing_inventory_page(filters):
    # Search may also match the part/color here; other filters retain set semantics.
    selected_copies = filter_missing_set_query(
        User_Set.query.join(
            RebrickableSets, User_Set.set_num == RebrickableSets.set_num
        ),
        filters,
        search=False,
    ).with_entities(User_Set.id)
    rows = []
    for model, kind in (
        (User_Parts, "Regular Part"),
        (UserMinifigurePart, "Minifigure Part"),
    ):
        query = model.query.filter(
            model.user_set_id.in_(selected_copies), model.have_quantity < model.quantity
        ).options(
            # Flask-SQLAlchemy instruments these legacy relationship descriptors.
            joinedload(cast(QueryableAttribute, model.user_set))
            .joinedload(cast(QueryableAttribute, User_Set.template_set))
            .joinedload(cast(QueryableAttribute, RebrickableSets.theme)),
            joinedload(cast(QueryableAttribute, model.rebrickable_part)).joinedload(
                cast(QueryableAttribute, RebrickableParts.category)
            ),
        )
        if filters.get("include_spare") == "false":
            query = query.filter(model.is_spare.is_(False))
        if filters.get("q"):
            pattern = f"%{filters['q']}%"
            query = query.filter(
                or_(
                    model.part_num.ilike(pattern),
                    model.rebrickable_part.has(RebrickableParts.name.ilike(pattern)),
                    model.rebrickable_color.has(RebrickableColors.name.ilike(pattern)),
                    model.user_set.has(
                        User_Set.template_set.has(
                            or_(
                                RebrickableSets.name.ilike(pattern),
                                RebrickableSets.set_num.ilike(pattern),
                                RebrickableSets.theme.has(
                                    RebrickableThemes.name.ilike(pattern)
                                ),
                            )
                        )
                    ),
                )
            )
        rows.extend((part, part.user_set, kind) for part in query.all())
    group = filters.get("group", "category")
    rows.sort(
        key=lambda row: (
            row[1].id
            if group == "box"
            else group_title(row[0], row[1], group).casefold(),
            group_title(row[0], row[1], group),
            row[0].rebrickable_color.name if row[0].rebrickable_color else "",
            row[0].part_num,
            row[1].id,
            row[2],
            row[0].id,
        )
    )
    size = filters["per_page"]
    page = min(filters["page"], max(1, ceil(len(rows) / size)))
    start = (page - 1) * size
    return MissingInventoryPage(
        rows[start : start + size],
        page,
        size,
        len(rows),
        sum(part.quantity - part.have_quantity for part, _copy, _kind in rows),
        len({copy.id for _part, copy, _kind in rows}),
        sum(
            part.quantity - part.have_quantity
            for part, _copy, _kind in rows
            if not part.is_spare
        ),
        sum(
            part.quantity - part.have_quantity
            for part, _copy, _kind in rows
            if part.is_spare
        ),
    )
