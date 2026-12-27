"""Box number suggestions against both legacy and physical shelf storage."""

from models import PartStorage, db
from sqlalchemy import func, text


def occupied_box_numbers(location, level, *, exclude_storage_id=None):
    legacy = db.session.query(PartStorage.box).filter(
        PartStorage.storage_unit_id.is_(None),
        func.trim(PartStorage.location) == location,
        func.trim(PartStorage.level) == level,
    )
    if exclude_storage_id is not None:
        legacy = legacy.filter(PartStorage.id != exclude_storage_id)

    # Follow the same placement edges as the warehouse, including boxes in stacks.
    physical = db.session.execute(
        text("""
            WITH RECURSIVE placed(unit_id) AS (
                SELECT p.unit_id FROM storage_placements p
                JOIN storage_locations shelf ON shelf.id = p.shelf_id
                JOIN storage_locations rack ON rack.id = shelf.parent_id
                WHERE rack.kind = 'rack' AND shelf.kind = 'shelf'
                    AND trim(rack.label) = :location AND trim(shelf.label) = :level
                UNION
                SELECT p.unit_id FROM storage_placements p
                JOIN placed ON p.support_unit_id = placed.unit_id
            )
            SELECT u.label FROM placed JOIN storage_units u ON u.id = placed.unit_id
            WHERE u.active
        """),
        {"location": location, "level": level},
    )
    numbers = set()
    for (label,) in [*legacy, *physical]:
        value = (label or "").strip()
        if value.isascii() and value.isdecimal():
            digits = value.lstrip("0")
            if 0 < len(digits) <= 10:
                numbers.add(int(digits))
    return numbers


def next_box_number(location, level):
    taken = occupied_box_numbers(location, level)
    return str(
        next(number for number in range(1, len(taken) + 2) if number not in taken)
    )
