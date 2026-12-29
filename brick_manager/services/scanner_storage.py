"""Box number suggestions against both legacy and physical shelf storage."""

import re

from models import PartStorage, RebrickableParts, db
from sqlalchemy import func, insert, text
from werkzeug.exceptions import BadRequest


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


def storage_family(part_num):
    """Follow catalog mold/alternate links in either direction, including siblings."""
    rows = (
        db.session.execute(
            text("""
        WITH RECURSIVE family(num) AS (
            VALUES (:part)
            UNION
            SELECT r.child_part_num FROM family f JOIN rebrickable_part_relationships r
                ON r.parent_part_num = f.num AND r.rel_type IN ('A', 'M')
            UNION
            SELECT r.parent_part_num FROM family f JOIN rebrickable_part_relationships r
                ON r.child_part_num = f.num AND r.rel_type IN ('A', 'M')
        )
        SELECT p.part_num, p.name,
            EXISTS (SELECT 1 FROM part_storage s WHERE s.part_num = p.part_num
                AND (s.storage_unit_id IS NOT NULL OR (s.location IS NOT NULL
                    AND s.level IS NOT NULL AND s.box IS NOT NULL))) AS stored,
            NOT EXISTS (SELECT 1 FROM rebrickable_part_relationships r
                WHERE r.child_part_num = p.part_num AND r.rel_type IN ('A','M')) AS root
        FROM family f JOIN rebrickable_parts p ON f.num = p.part_num
        ORDER BY p.part_num
    """),
            {"part": part_num},
        )
        .mappings()
        .all()
    )
    return (
        [
            dict(
                part_num=r.part_num,
                name=r.name,
                stored=bool(r.stored),
                root=bool(r.root),
            )
            for r in rows
        ]
        if len(rows) > 1
        else []
    )


def register_scanner_variant(part_num, name):
    """Only an explicit separate-box assignment may register a missing catalog ID."""
    match = re.fullmatch(r"([0-9]+)[A-Za-z][A-Za-z0-9]*", part_num)
    if (
        not match
        or len(part_num) > 80
        or not isinstance(name, str)
        or not 1 <= len(name.strip()) <= 500
    ):
        raise BadRequest("Ungültige Variante oder Bezeichnung.")
    if db.session.get(RebrickableParts, part_num) is not None:
        return
    base = db.session.get(RebrickableParts, match[1])
    if base is None:
        raise BadRequest("Basisteil fehlt im Katalog.")
    db.session.execute(
        insert(RebrickableParts).values(
            part_num=part_num, name=name.strip(), part_cat_id=base.part_cat_id
        )
    )
