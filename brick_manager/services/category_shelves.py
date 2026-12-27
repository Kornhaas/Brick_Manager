"""Category hints for the desktop storage dialog."""

from models import PartStorage, RebrickableParts, db
from sqlalchemy import distinct, func


def category_shelves(part):
    location = func.trim(PartStorage.location)
    level = func.trim(PartStorage.level)
    count = func.count(distinct(PartStorage.part_num))
    rows = (
        db.session.query(location, level, count)
        .select_from(PartStorage)
        .join(RebrickableParts, RebrickableParts.part_num == PartStorage.part_num)
        .filter(
            RebrickableParts.part_cat_id == part.part_cat_id,
            PartStorage.part_num != part.part_num,
            PartStorage.storage_unit_id.is_(None),
            (PartStorage.quantity.is_(None) | (PartStorage.quantity > 0)),
            location != "",
            level != "",
        )
        .group_by(location, level)
        .order_by(count.desc(), location, level)
        .limit(3)
    )
    return [
        {"location": shelf, "level": tier, "part_count": total}
        for shelf, tier, total in rows
    ]
