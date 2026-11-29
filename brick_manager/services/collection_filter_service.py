"""Shared collection filters; physical warehouse quantities are not involved."""

from models import (
    RebrickableSets,
    RebrickableThemes,
    User_Parts,
    User_Set,
    UserMinifigurePart,
    db,
)
from sqlalchemy import or_

from services.missing_parts_filter_service import parse_box_filter


def quantity_predicates():
    missing = or_(
        User_Set.parts_in_set.any(User_Parts.have_quantity < User_Parts.quantity),
        User_Set.user_minifigure_parts.any(
            UserMinifigurePart.have_quantity < UserMinifigurePart.quantity
        ),
    )
    has_parts = or_(User_Set.parts_in_set.any(), User_Set.user_minifigure_parts.any())
    owned = or_(
        User_Set.parts_in_set.any(User_Parts.have_quantity > 0),
        User_Set.user_minifigure_parts.any(UserMinifigurePart.have_quantity > 0),
    )
    return missing, has_parts, owned


def filter_set_query(query, filters, *, search=True):
    """Apply identical box, theme, status, ownership and label semantics."""
    expression = filters.get("box_id")
    if expression not in (None, ""):
        query = query.filter(
            User_Set.id.in_([int(value) for value in parse_box_filter(str(expression))])
        )
    if filters.get("theme"):
        query = query.filter(
            RebrickableSets.theme.has(RebrickableThemes.name == filters["theme"])
        )
    if filters.get("status"):
        query = query.filter(User_Set.status == filters["status"])
    if filters.get("label") in {"printed", "not-printed"}:
        query = query.filter(User_Set.label_printed.is_(filters["label"] == "printed"))
    if search and filters.get("q"):
        text = str(filters["q"])
        pattern = f"%{text}%"
        conditions = [
            RebrickableSets.set_num.ilike(pattern),
            RebrickableSets.name.ilike(pattern),
            RebrickableSets.theme.has(RebrickableThemes.name.ilike(pattern)),
        ]
        if text.isdecimal() and 0 < int(text) <= 2**63 - 1:
            conditions.append(User_Set.id == int(text))
        query = query.filter(or_(*conditions))
    missing, has_parts, owned = quantity_predicates()
    if filters.get("completion") == "incomplete":
        query = query.filter(missing)
    elif filters.get("completion") == "complete":
        query = query.filter(has_parts, ~missing)
    elif filters.get("completion") == "no-parts":
        query = query.filter(~owned)
    return query


def collection_themes():
    return [
        name
        for (name,) in db.session.query(RebrickableThemes.name)
        .distinct()
        .order_by(RebrickableThemes.name)
        .all()
    ]
