"""Read a physical set box and its counted inventory in one snapshot."""

from models import (
    RebrickableColors,
    RebrickableParts,
    RebrickableSets,
    User_Parts,
    User_Set,
    UserMinifigurePart,
    db,
)
from sqlalchemy import literal, select, union_all

from services.set_location_batch_service import MAX_BOX_ID, LocationBatchError
from services.set_storage_service import coordinates


def _inventory_rows(box_id):
    selects = []
    for model, source, figure_id in (
        (User_Parts, "set", literal(None)),
        (UserMinifigurePart, "minifigure", UserMinifigurePart.minifigure_id),
    ):
        selects.append(
            select(
                literal(source).label("source"),
                model.id.label("inventory_row_id"),
                model.user_set_id,
                figure_id.label("minifigure_id"),
                model.part_num,
                model.color_id,
                model.quantity,
                model.have_quantity,
                model.is_spare,
            ).where(model.user_set_id == box_id)
        )
    return union_all(*selects).subquery()


def set_box_info(box_id):
    """Keep regular and minifigure ownership rows tied to this physical copy."""
    if type(box_id) is not int or not 1 <= box_id <= MAX_BOX_ID:
        raise LocationBatchError(
            400, "invalid_field", "Ungültige Boxnummer.", field="box_id"
        )
    inventory = _inventory_rows(box_id)
    query = (
        select(
            User_Set.set_num,
            User_Set.storage_location,
            User_Set.status,
            RebrickableSets.name.label("set_name"),
            inventory,
            RebrickableParts.name.label("part_name"),
            RebrickableColors.name.label("color"),
        )
        .select_from(User_Set)
        .outerjoin(RebrickableSets, RebrickableSets.set_num == User_Set.set_num)
        .outerjoin(inventory, inventory.c.user_set_id == User_Set.id)
        .outerjoin(RebrickableParts, RebrickableParts.part_num == inventory.c.part_num)
        .outerjoin(RebrickableColors, RebrickableColors.id == inventory.c.color_id)
        .where(User_Set.id == box_id)
        .order_by(
            inventory.c.part_num,
            inventory.c.color_id,
            inventory.c.source,
            inventory.c.inventory_row_id,
        )
    )
    rows = db.session.execute(query).all()
    if not rows:
        raise LocationBatchError(
            404, "box_not_found", "Setbox nicht gefunden.", box_id=box_id
        )
    box = rows[0]
    tower, position = coordinates(box.storage_location) or (None, None)
    missing = {"main": [], "spare": []}
    if box.status != "sealed" and box.inventory_row_id is not None:
        for row in rows:
            have = row.have_quantity or 0
            deficit = row.quantity - have
            if deficit <= 0:
                continue
            missing["spare" if row.is_spare else "main"].append(
                {
                    "source": row.source,
                    "id": row.inventory_row_id,
                    "minifigure_id": row.minifigure_id,
                    "part_num": row.part_num,
                    "name": row.part_name,
                    "color_id": row.color_id,
                    "color": row.color,
                    "required_quantity": row.quantity,
                    "have_quantity": have,
                    "missing_quantity": deficit,
                }
            )
    return {
        "box_id": box_id,
        "set_num": box.set_num,
        "set_name": box.set_name,
        "status": box.status,
        "storage_location": box.storage_location,
        "tower": tower,
        "position": position,
        "inventory_recorded": box.inventory_row_id is not None,
        "missing_parts": {
            kind: {
                "quantity": sum(item["missing_quantity"] for item in items),
                "items": items,
            }
            for kind, items in missing.items()
        },
    }
