"""Shared collection filters; physical warehouse quantities are not involved."""

from models import (
    RebrickableSets,
    RebrickableThemes,
    User_Parts,
    User_Set,
    UserMinifigurePart,
    db,
)
from sqlalchemy import and_, or_

from services.missing_parts_filter_service import parse_box_filter


def quantity_predicates():
    sealed = User_Set.status == "sealed"
    missing = and_(
        User_Set.status.is_distinct_from("sealed"),
        or_(
            User_Set.parts_in_set.any(
                and_(
                    User_Parts.is_spare.is_(False),
                    User_Parts.have_quantity < User_Parts.quantity,
                )
            ),
            User_Set.user_minifigure_parts.any(
                and_(
                    UserMinifigurePart.is_spare.is_(False),
                    UserMinifigurePart.have_quantity < UserMinifigurePart.quantity,
                )
            ),
        ),
    )
    has_parts = or_(
        sealed,
        User_Set.parts_in_set.any(User_Parts.is_spare.is_(False)),
        User_Set.user_minifigure_parts.any(UserMinifigurePart.is_spare.is_(False)),
    )
    owned = or_(
        sealed,
        User_Set.parts_in_set.any(
            and_(User_Parts.is_spare.is_(False), User_Parts.have_quantity > 0)
        ),
        User_Set.user_minifigure_parts.any(
            and_(
                UserMinifigurePart.is_spare.is_(False),
                UserMinifigurePart.have_quantity > 0,
            )
        ),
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
            User_Set.storage_location.ilike(pattern),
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


def filter_missing_set_query(query, filters, *, search=True):
    """Share the sealed-copy exclusion across HTML and legacy JSON readers."""
    return filter_set_query(query, filters, search=search).filter(
        User_Set.status.is_distinct_from("sealed")
    )


def collection_themes():
    return [
        name
        for (name,) in db.session.query(RebrickableThemes.name)
        .distinct()
        .order_by(RebrickableThemes.name)
        .all()
    ]
