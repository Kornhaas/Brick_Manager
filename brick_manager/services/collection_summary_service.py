"""Page-scoped scalar collection summaries without materializing inventories."""

from models import User_Parts, User_Set, UserMinifigurePart, db
from sqlalchemy import func

from services.collection_ownership_service import effective_owned_quantity


def set_quantity_totals(set_ids):
    """Separate building requirements and spares across both quantity models."""
    identifiers = list(set_ids)
    if not identifiers:
        return {}
    totals = {
        identifier: {"required": 0, "owned": 0, "spare_required": 0, "spare_owned": 0}
        for identifier in identifiers
    }
    for model in (User_Parts, UserMinifigurePart):
        rows = (
            db.session.query(
                model.user_set_id,
                model.is_spare,
                func.coalesce(func.sum(model.quantity), 0),
                func.coalesce(func.sum(effective_owned_quantity(model)), 0),
            )
            .join(User_Set, model.user_set_id == User_Set.id)
            .filter(model.user_set_id.in_(identifiers))
            .group_by(model.user_set_id, model.is_spare)
            .all()
        )
        for identifier, spare, required, owned in rows:
            prefix = "spare_" if spare else ""
            totals[identifier][prefix + "required"] += int(required)
            totals[identifier][prefix + "owned"] += int(owned)
    return totals
